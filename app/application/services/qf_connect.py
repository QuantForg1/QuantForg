"""QuantForg Connect: read-only links between a customer's MT5 accounts and QuantForg.

The account a customer connects on the Broker page appears here by itself
(source 'broker'): one connection serves the journal and discipline
pages. QuantForg's own reader reads it; the password stays in the broker vault
and is never copied here.

Older ways in, all read-only (QuantForg never places orders through Connect):
• Direct: login, password and server, synced by a cloud MT5 provider
  (see broker_sync.py). QuantForg keeps only the provider's account id.
• The QuantForg Connect EA on the customer's own MT5 terminal posts the
  account state and newly closed trades every minute, authenticated by a
  per-account key that is shown once and stored only as a SHA-256 hash.
• An uploaded MT5 history report (HTML) or CSV.

Feeds the trading journal and the discipline score.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import uuid4

from core.logging import get_logger

logger = get_logger(__name__)

MAX_ACCOUNTS_PER_USER = 10
MAX_TRADES_PER_SYNC = 500
SNAPSHOT_EVERY = timedelta(minutes=5)
KEY_PREFIX = "qfc_"
# Accounts read live, as opposed to an uploaded report.
LIVE_SOURCES = ("broker", "ea", "direct")
DISCONNECTED = "disconnected"

_CREATE = """
CREATE TABLE IF NOT EXISTS public.connect_accounts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    label TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'ea',
    key_hash TEXT UNIQUE,
    login TEXT,
    server TEXT,
    company TEXT,
    currency TEXT,
    trade_mode TEXT,
    balance NUMERIC,
    equity NUMERIC,
    margin NUMERIC,
    floating NUMERIC,
    day_start_balance NUMERIC,
    positions JSONB NOT NULL DEFAULT '[]'::jsonb,
    last_sync_at TIMESTAMPTZ,
    last_snapshot_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS connect_accounts_user ON public.connect_accounts (user_id);
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS provider_ref TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS provider_region TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS sync_status TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS sync_error TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS
    history_synced_until TIMESTAMPTZ;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS secret_enc TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS last_try_at TIMESTAMPTZ;
ALTER TABLE public.connect_accounts ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.journal_trades (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    ticket TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    volume NUMERIC NOT NULL DEFAULT 0,
    open_time TIMESTAMPTZ NOT NULL,
    open_price NUMERIC,
    close_time TIMESTAMPTZ NOT NULL,
    close_price NUMERIC,
    sl NUMERIC,
    tp NUMERIC,
    commission NUMERIC NOT NULL DEFAULT 0,
    swap NUMERIC NOT NULL DEFAULT 0,
    profit NUMERIC NOT NULL DEFAULT 0,
    note TEXT,
    tags TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (account_id, ticket)
);
CREATE INDEX IF NOT EXISTS journal_trades_user_time
    ON public.journal_trades (user_id, close_time DESC);
ALTER TABLE public.journal_trades ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.connect_equity_snapshots (
    account_id TEXT NOT NULL,
    at TIMESTAMPTZ NOT NULL,
    balance NUMERIC NOT NULL,
    equity NUMERIC NOT NULL,
    PRIMARY KEY (account_id, at)
);
ALTER TABLE public.connect_equity_snapshots ENABLE ROW LEVEL SECURITY
"""

_ACCOUNTS: dict[str, dict[str, Any]] = {}
_TRADES: dict[str, dict[str, Any]] = {}
_SNAPS: list[dict[str, Any]] = []
_schema_ready = False


class ConnectError(ValueError):
    pass


def _db() -> bool:
    global _schema_ready
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
    )

    if not direct_postgres_available():
        return False
    if not _schema_ready:
        for stmt in _CREATE.strip().split(";"):
            if stmt.strip():
                execute(stmt)
        _schema_ready = True
    return True


def reset_for_tests() -> None:
    _ACCOUNTS.clear()
    _TRADES.clear()
    _SNAPS.clear()


def _fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import fetch

    return fetch(sql, *args)


def _exec(sql: str, *args: Any) -> None:
    from app.infrastructure.persistence.direct_postgres import execute

    execute(sql, *args)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _f(v: Any) -> float | None:
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _iso(v: Any) -> Any:
    return v.isoformat() if hasattr(v, "isoformat") else v


def _mode(raw: Any) -> str | None:
    text = str(raw or "").strip().lower()
    if text in ("demo", "0", "account_trade_mode_demo"):
        return "demo"
    if text in ("contest", "1", "account_trade_mode_contest"):
        return "contest"
    if text in ("real", "live", "2", "account_trade_mode_real"):
        return "real"
    return None


# ---------------------------------------------------------------- accounts


def _public_account(r: dict[str, Any]) -> dict[str, Any]:
    positions = r.get("positions") or []
    if isinstance(positions, str):
        try:
            positions = json.loads(positions)
        except ValueError:
            positions = []
    last = r.get("last_sync_at")
    online = False
    if last is not None:
        when = last if isinstance(last, datetime) else datetime.fromisoformat(str(last))
        online = datetime.now(UTC) - when < timedelta(minutes=5)
    return {
        "id": r["id"],
        "label": r["label"],
        "source": r.get("source") or "ea",
        "login": r.get("login"),
        "server": r.get("server"),
        "company": r.get("company"),
        "currency": r.get("currency"),
        "trade_mode": r.get("trade_mode"),
        "balance": _f(r.get("balance")),
        "equity": _f(r.get("equity")),
        "margin": _f(r.get("margin")),
        "floating": _f(r.get("floating")),
        "day_start_balance": _f(r.get("day_start_balance")),
        "positions": positions,
        "last_sync_at": _iso(last),
        "online": online,
        "sync_status": r.get("sync_status"),
        "sync_error": r.get("sync_error"),
        "created_at": _iso(r.get("created_at")),
    }


_ADOPT_SQL = """
INSERT INTO public.connect_accounts AS c
  (id, user_id, label, source, login, server, trade_mode, provider_ref,
   provider_region, sync_status)
SELECT DISTINCT ON (1)
       md5(a.user_id::text || '|' || a.broker_id::text || '|'
           || a.external_account_id),
       a.user_id::text,
       COALESCE(NULLIF(btrim(a.label), ''), 'MT5 account'),
       'broker', a.external_account_id, a.server,
       CASE lower(a.environment::text) WHEN 'demo' THEN 'demo' ELSE 'real' END,
       a.id::text, 'self', 'connecting'
  FROM public.broker_accounts a
 WHERE lower(a.status::text) = 'active'
   AND a.external_account_id ~ '^[0-9]+$' AND btrim(a.server) <> ''
   AND ($1::text IS NULL OR a.user_id::text = $1)
   AND EXISTS (SELECT 1 FROM public.broker_credentials k
                WHERE k.broker_account_id = a.id
                  AND lower(k.credential_type::text) = 'password'
                  AND COALESCE(lower(k.status::text), 'active') = 'active')
 ORDER BY 1, a.updated_at DESC
ON CONFLICT (id) DO UPDATE SET
  provider_ref = EXCLUDED.provider_ref, label = EXCLUDED.label,
  server = EXCLUDED.server, sync_status = 'connecting', sync_error = NULL,
  last_try_at = NULL
WHERE c.provider_ref IS DISTINCT FROM EXCLUDED.provider_ref
   OR c.sync_status = 'disconnected'
"""
_RELEASE_SQL = """
UPDATE public.connect_accounts c
   SET sync_status = 'disconnected', sync_error = NULL, positions = '[]'::jsonb
 WHERE c.source = 'broker' AND c.sync_status IS DISTINCT FROM 'disconnected'
   AND ($1::text IS NULL OR c.user_id = $1)
   AND NOT EXISTS (SELECT 1 FROM public.broker_accounts a
                    WHERE a.id::text = c.provider_ref
                      AND lower(a.status::text) = 'active')
"""


def adopt_broker_accounts(user_id: str | None = None) -> None:
    """Follow the Broker page: what is connected there is linked here.

    Connecting the same login again continues the same journal. Disconnecting
    stops the reading and keeps the history. Never raises: the pages must still
    open when this cannot run.
    """
    if not _db():
        return
    try:
        _exec(_RELEASE_SQL, user_id)
        _exec(_ADOPT_SQL, user_id)
    except Exception as exc:
        logger.warning("connect_adopt_failed", error_type=type(exc).__name__)


def linked_broker_account(broker_account_id: str) -> dict[str, Any] | None:
    """The journal account of one account connected on the Broker page."""
    sql = (
        "SELECT * FROM public.connect_accounts WHERE source = 'broker' "
        "AND provider_ref = $1 AND sync_status IS DISTINCT FROM 'disconnected'"
    )
    if not _db():
        return next(
            (
                dict(a)
                for a in _ACCOUNTS.values()
                if a.get("source") == "broker"
                and a.get("provider_ref") == broker_account_id
                and a.get("sync_status") != DISCONNECTED
            ),
            None,
        )
    rows = _fetch(sql, broker_account_id)
    if not rows:  # connected a moment ago
        adopt_broker_accounts()
        rows = _fetch(sql, broker_account_id)
    return rows[0] if rows else None


def list_accounts(user_id: str) -> list[dict[str, Any]]:
    if _db():
        adopt_broker_accounts(user_id)
        rows = _fetch(
            "SELECT * FROM public.connect_accounts WHERE user_id = $1 "
            "ORDER BY (sync_status = 'disconnected') IS TRUE, created_at",
            user_id,
        )
    else:
        rows = sorted(
            (a for a in _ACCOUNTS.values() if a["user_id"] == user_id),
            key=lambda a: a["created_at"],
        )
    return [_public_account(dict(r)) for r in rows]


def get_account(user_id: str, account_id: str) -> dict[str, Any] | None:
    raw = _raw_account(account_id)
    if raw is None or raw["user_id"] != user_id:
        return None
    return _public_account(raw)


def _raw_account(account_id: str) -> dict[str, Any] | None:
    if _db():
        rows = _fetch("SELECT * FROM public.connect_accounts WHERE id = $1", account_id)
        return dict(rows[0]) if rows else None
    a = _ACCOUNTS.get(account_id)
    return dict(a) if a else None


def create_account(
    user_id: str,
    label: str,
    source: str = "ea",
    *,
    provider_ref: str | None = None,
    provider_region: str | None = None,
    login: str | None = None,
    server: str | None = None,
    secret_enc: str | None = None,
) -> dict[str, Any]:
    """Returns the account and, for EA links, the key (shown once)."""
    label = " ".join((label or "").split())[:60] or "My MT5 account"
    if source not in ("ea", "upload", "direct"):
        raise ConnectError("Unknown source")
    if len(list_accounts(user_id)) >= MAX_ACCOUNTS_PER_USER:
        raise ConnectError(f"You can link up to {MAX_ACCOUNTS_PER_USER} accounts.")
    account_id = uuid4().hex
    key = KEY_PREFIX + secrets.token_urlsafe(24) if source == "ea" else None
    key_hash = _hash(key) if key else None
    now = datetime.now(UTC)
    if _db():
        _exec(
            "INSERT INTO public.connect_accounts "
            "(id, user_id, label, source, key_hash, created_at, provider_ref, "
            "provider_region, login, server, sync_status, secret_enc) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)",
            account_id,
            user_id,
            label,
            source,
            key_hash,
            now,
            provider_ref,
            provider_region,
            login,
            server,
            "connecting" if source == "direct" else None,
            secret_enc,
        )
    else:
        _ACCOUNTS[account_id] = {
            "id": account_id,
            "user_id": user_id,
            "label": label,
            "source": source,
            "key_hash": key_hash,
            "positions": [],
            "created_at": now,
            "provider_ref": provider_ref,
            "provider_region": provider_region,
            "login": login,
            "server": server,
            "sync_status": "connecting" if source == "direct" else None,
            "secret_enc": secret_enc,
        }
    acc = get_account(user_id, account_id)
    assert acc is not None
    return {"account": acc, "key": key}


def rotate_key(user_id: str, account_id: str) -> str:
    acc = get_account(user_id, account_id)
    if acc is None or acc["source"] != "ea":
        raise ConnectError("Account not found")
    key = KEY_PREFIX + secrets.token_urlsafe(24)
    if _db():
        _exec(
            "UPDATE public.connect_accounts SET key_hash = $1 "
            "WHERE id = $2 AND user_id = $3",
            _hash(key),
            account_id,
            user_id,
        )
    else:
        _ACCOUNTS[account_id]["key_hash"] = _hash(key)
    return key


def rename_account(user_id: str, account_id: str, label: str) -> None:
    label = " ".join((label or "").split())[:60]
    if not label or get_account(user_id, account_id) is None:
        raise ConnectError("Account not found")
    if _db():
        _exec(
            "UPDATE public.connect_accounts SET label = $1 "
            "WHERE id = $2 AND user_id = $3",
            label,
            account_id,
            user_id,
        )
    else:
        _ACCOUNTS[account_id]["label"] = label


def delete_account(user_id: str, account_id: str) -> None:
    if get_account(user_id, account_id) is None:
        raise ConnectError("Account not found")
    if _db():
        _exec(
            "DELETE FROM public.journal_trades WHERE account_id = $1 AND user_id = $2",
            account_id,
            user_id,
        )
        _exec(
            "DELETE FROM public.connect_equity_snapshots WHERE account_id = $1",
            account_id,
        )
        _exec(
            "DELETE FROM public.connect_accounts WHERE id = $1 AND user_id = $2",
            account_id,
            user_id,
        )
    else:
        _ACCOUNTS.pop(account_id, None)
        for k in [k for k, t in _TRADES.items() if t["account_id"] == account_id]:
            _TRADES.pop(k)
        _SNAPS[:] = [s for s in _SNAPS if s["account_id"] != account_id]


# ------------------------------------------------------------------- trades


def _trade_row(
    user_id: str, account_id: str, t: dict[str, Any]
) -> dict[str, Any] | None:
    from app.application.services.mt5_statement import parse_num, parse_time

    def when(v: Any) -> datetime | None:
        if isinstance(v, datetime):
            return v if v.tzinfo else v.replace(tzinfo=UTC)
        if isinstance(v, (int, float)) and v > 0:
            return datetime.fromtimestamp(float(v), tz=UTC)
        s = str(v or "")
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=UTC)
        except ValueError:
            return parse_time(s)

    side = str(t.get("side") or t.get("type") or "").lower()
    side = "buy" if side.startswith("b") else "sell" if side.startswith("s") else ""
    o, c = when(t.get("open_time")), when(t.get("close_time"))
    profit = parse_num(str(t.get("profit"))) if t.get("profit") is not None else None
    symbol = str(t.get("symbol") or "").strip().upper()[:24]
    ticket = str(t.get("ticket") or "").strip()[:40]
    if not side or o is None or c is None or profit is None or not symbol or not ticket:
        return None
    return {
        "id": uuid4().hex,
        "user_id": user_id,
        "account_id": account_id,
        "ticket": ticket,
        "symbol": symbol,
        "side": side,
        "volume": _f(t.get("volume")) or 0.0,
        "open_time": o,
        "open_price": _f(t.get("open_price")),
        "close_time": c,
        "close_price": _f(t.get("close_price")),
        "sl": _f(t.get("sl")) or None,
        "tp": _f(t.get("tp")) or None,
        "commission": _f(t.get("commission")) or 0.0,
        "swap": _f(t.get("swap")) or 0.0,
        "profit": profit,
    }


def upsert_trades(
    user_id: str, account_id: str, trades: list[dict[str, Any]]
) -> tuple[int, int]:
    """(added, skipped). Existing tickets keep their notes and tags."""
    added = skipped = 0
    for t in trades:
        row = _trade_row(user_id, account_id, t)
        if row is None:
            skipped += 1
            continue
        if _db():
            res = _fetch(
                "INSERT INTO public.journal_trades (id, user_id, account_id, ticket, "
                "symbol, side, volume, open_time, open_price, close_time, "
                "close_price, sl, tp, commission, swap, profit) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16) "
                "ON CONFLICT (account_id, ticket) DO NOTHING RETURNING id",
                row["id"],
                user_id,
                account_id,
                row["ticket"],
                row["symbol"],
                row["side"],
                row["volume"],
                row["open_time"],
                row["open_price"],
                row["close_time"],
                row["close_price"],
                row["sl"],
                row["tp"],
                row["commission"],
                row["swap"],
                row["profit"],
            )
            added += 1 if res else 0
        else:
            key = f"{account_id}|{row['ticket']}"
            if key not in _TRADES:
                _TRADES[key] = row
                added += 1
    return added, skipped


def _public_trade(r: dict[str, Any]) -> dict[str, Any]:
    profit = _f(r.get("profit")) or 0.0
    commission = _f(r.get("commission")) or 0.0
    swap = _f(r.get("swap")) or 0.0
    return {
        "id": r["id"],
        "account_id": r["account_id"],
        "ticket": r["ticket"],
        "symbol": r["symbol"],
        "side": r["side"],
        "volume": _f(r.get("volume")),
        "open_time": _iso(r["open_time"]),
        "open_price": _f(r.get("open_price")),
        "close_time": _iso(r["close_time"]),
        "close_price": _f(r.get("close_price")),
        "sl": _f(r.get("sl")),
        "tp": _f(r.get("tp")),
        "commission": commission,
        "swap": swap,
        "profit": profit,
        "net": round(profit + commission + swap, 2),
        "note": r.get("note"),
        "tags": [x for x in (r.get("tags") or "").split(",") if x],
    }


def list_trades(
    user_id: str, *, account_id: str | None = None, days: int = 365, limit: int = 5000
) -> list[dict[str, Any]]:
    since = datetime.now(UTC) - timedelta(days=max(1, min(days, 3650)))
    if _db():
        if account_id:
            rows = _fetch(
                "SELECT * FROM public.journal_trades "
                "WHERE user_id = $1 AND account_id = $2 "
                "AND close_time >= $3 ORDER BY close_time DESC LIMIT $4",
                user_id,
                account_id,
                since,
                limit,
            )
        else:
            rows = _fetch(
                "SELECT * FROM public.journal_trades "
                "WHERE user_id = $1 AND close_time >= $2 "
                "ORDER BY close_time DESC LIMIT $3",
                user_id,
                since,
                limit,
            )
    else:
        rows = sorted(
            (
                t
                for t in _TRADES.values()
                if t["user_id"] == user_id
                and (not account_id or t["account_id"] == account_id)
                and t["close_time"] >= since
            ),
            key=lambda t: t["close_time"],
            reverse=True,
        )[:limit]
    return [_public_trade(dict(r)) for r in rows]


def update_trade(
    user_id: str, trade_id: str, *, note: str | None, tags: list[str] | None
) -> None:
    clean_note = (note or "").strip()[:1000] or None
    clean_tags = (
        ",".join(
            sorted(
                {
                    " ".join(t.split())[:24].lower()
                    for t in (tags or [])
                    if t and t.strip()
                }
            )[:8]
        )
        or None
    )
    if _db():
        _exec(
            "UPDATE public.journal_trades SET note = $1, tags = $2 "
            "WHERE id = $3 AND user_id = $4",
            clean_note,
            clean_tags,
            trade_id,
            user_id,
        )
        return
    for t in _TRADES.values():
        if t["id"] == trade_id and t["user_id"] == user_id:
            t["note"], t["tags"] = clean_note, clean_tags
            return
    raise ConnectError("Trade not found")


def import_statement(
    user_id: str,
    data: bytes,
    filename: str,
    *,
    account_id: str | None = None,
    label: str = "",
) -> dict[str, Any]:
    from app.application.services.mt5_statement import parse_statement

    parsed = parse_statement(data, filename)
    if account_id:
        if get_account(user_id, account_id) is None:
            raise ConnectError("Account not found")
    else:
        name = label or (
            f"MT5 {parsed.account}" if parsed.account else "Imported history"
        )
        account_id = create_account(user_id, name[:60], source="upload")["account"][
            "id"
        ]
    trades = [
        {
            "ticket": t.ticket,
            "symbol": t.symbol,
            "side": t.side,
            "volume": t.volume,
            "open_time": t.open_time,
            "open_price": t.open_price,
            "close_time": t.close_time,
            "close_price": t.close_price,
            "sl": t.sl,
            "tp": t.tp,
            "commission": t.commission,
            "swap": t.swap,
            "profit": t.profit,
        }
        for t in parsed.trades
    ]
    added, bad = upsert_trades(user_id, account_id, trades)
    if parsed.currency and _db():
        _exec(
            "UPDATE public.connect_accounts "
            "SET currency = COALESCE(currency, $1) WHERE id = $2",
            parsed.currency,
            account_id,
        )
    return {
        "account_id": account_id,
        "found": len(parsed.trades),
        "added": added,
        "duplicates": len(parsed.trades) - added - bad,
        "skipped": parsed.skipped + bad,
        "format": parsed.fmt,
    }


# --------------------------------------------------------------------- sync


def account_for_key(key: str) -> dict[str, Any] | None:
    if not key or not key.startswith(KEY_PREFIX) or len(key) > 80:
        return None
    h = _hash(key)
    if _db():
        rows = _fetch("SELECT * FROM public.connect_accounts WHERE key_hash = $1", h)
        return dict(rows[0]) if rows else None
    return next((dict(a) for a in _ACCOUNTS.values() if a.get("key_hash") == h), None)


def sync(
    key: str, payload: dict[str, Any], *, now: datetime | None = None
) -> dict[str, Any]:
    acc = account_for_key(key)
    if acc is None:
        raise PermissionError("Unknown or revoked key")
    return apply_sync(acc, payload, now=now)


def apply_sync(
    acc: dict[str, Any], payload: dict[str, Any], *, now: datetime | None = None
) -> dict[str, Any]:
    """Store an account state (EA or direct provider) and new closed trades."""
    now = now or datetime.now(UTC)
    raw_acc = payload.get("account")
    a: dict[str, Any] = raw_acc if isinstance(raw_acc, dict) else {}
    raw_pos = payload.get("positions")
    positions_in: list[Any] = raw_pos if isinstance(raw_pos, list) else []
    positions = [
        {
            "ticket": str(p.get("ticket") or "")[:40],
            "symbol": str(p.get("symbol") or "").upper()[:24],
            "side": (
                "buy"
                if str(p.get("side") or p.get("type") or "").lower().startswith("b")
                else "sell"
            ),
            "volume": _f(p.get("volume")),
            "open_price": _f(p.get("open_price")),
            "sl": _f(p.get("sl")),
            "tp": _f(p.get("tp")),
            "profit": _f(p.get("profit")),
            "open_time": str(p.get("open_time") or "")[:32],
        }
        for p in positions_in[:200]
        if isinstance(p, dict)
    ]
    fields = {
        "login": str(a.get("login") or "")[:32] or None,
        "server": str(a.get("server") or "")[:80] or None,
        "company": str(a.get("company") or "")[:80] or None,
        "currency": str(a.get("currency") or "")[:8].upper() or None,
        "trade_mode": _mode(a.get("trade_mode")),
        "balance": _f(a.get("balance")),
        "equity": _f(a.get("equity")),
        "margin": _f(a.get("margin")),
        "floating": _f(a.get("profit")),
        "day_start_balance": _f(a.get("day_start_balance")),
    }
    if fields["balance"] is None or fields["equity"] is None:
        raise ConnectError("account.balance and account.equity are required")
    take_snapshot = True
    last_snap = acc.get("last_snapshot_at")
    if last_snap is not None:
        ls = (
            last_snap
            if isinstance(last_snap, datetime)
            else datetime.fromisoformat(str(last_snap))
        )
        take_snapshot = now - ls >= SNAPSHOT_EVERY
    if _db():
        sql = (
            "UPDATE public.connect_accounts SET login=$1, server=$2, company=$3, "
            "currency=$4, trade_mode=$5, balance=$6, equity=$7, margin=$8, "
            "floating=$9, day_start_balance=$10, positions=$11::jsonb, "
            "last_sync_at=$12, last_snapshot_at=$12 WHERE id=$13"
            if take_snapshot
            else "UPDATE public.connect_accounts SET login=$1, server=$2, company=$3, "
            "currency=$4, trade_mode=$5, balance=$6, equity=$7, margin=$8, "
            "floating=$9, day_start_balance=$10, positions=$11::jsonb, "
            "last_sync_at=$12 WHERE id=$13"
        )
        _exec(
            sql,
            fields["login"],
            fields["server"],
            fields["company"],
            fields["currency"],
            fields["trade_mode"],
            fields["balance"],
            fields["equity"],
            fields["margin"],
            fields["floating"],
            fields["day_start_balance"],
            json.dumps(positions),
            now,
            acc["id"],
        )
        if take_snapshot:
            _exec(
                "INSERT INTO public.connect_equity_snapshots "
                "(account_id, at, balance, equity) "
                "VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING",
                acc["id"],
                now,
                fields["balance"],
                fields["equity"],
            )
    else:
        _ACCOUNTS[acc["id"]].update(fields, positions=positions, last_sync_at=now)
        if take_snapshot:
            _ACCOUNTS[acc["id"]]["last_snapshot_at"] = now
            _SNAPS.append(
                {
                    "account_id": acc["id"],
                    "at": now,
                    "balance": fields["balance"],
                    "equity": fields["equity"],
                }
            )
    raw_trades = payload.get("trades")
    trades_in: list[Any] = raw_trades if isinstance(raw_trades, list) else []
    added, skipped = upsert_trades(
        str(acc["user_id"]),
        acc["id"],
        [t for t in trades_in[:MAX_TRADES_PER_SYNC] if isinstance(t, dict)],
    )
    return {"ok": True, "added": added, "skipped": skipped, "next_sync_seconds": 60}


def snapshots(
    account_id: str, *, since: datetime | None = None
) -> list[dict[str, Any]]:
    since = since or datetime.now(UTC) - timedelta(days=60)
    if _db():
        rows = _fetch(
            "SELECT at, balance, equity FROM public.connect_equity_snapshots "
            "WHERE account_id = $1 AND at >= $2 ORDER BY at",
            account_id,
            since,
        )
    else:
        rows = [s for s in _SNAPS if s["account_id"] == account_id and s["at"] >= since]
    return [
        {"at": _iso(r["at"]), "balance": _f(r["balance"]), "equity": _f(r["equity"])}
        for r in rows
    ]


# -------------------------------------------------------------------- stats

_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_SESSION_ORDER = ["Asia", "London", "London/NY overlap", "New York", "Late"]


def stats(trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Journal statistics from closed trades (net of commission and swap)."""
    n = len(trades)
    if n == 0:
        return {"trades": 0}
    nets = [float(t["net"]) for t in trades]
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x < 0]
    gross_win, gross_loss = sum(wins), -sum(losses)
    ordered = sorted(trades, key=lambda t: t["close_time"])
    eq = peak = 0.0
    max_dd = 0.0
    streak = worst = 0
    curve: list[dict[str, Any]] = []
    for t in ordered:
        eq += float(t["net"])
        peak = max(peak, eq)
        max_dd = max(max_dd, peak - eq)
        if float(t["net"]) < 0:
            streak += 1
            worst = max(worst, streak)
        else:
            streak = 0
        curve.append({"t": t["close_time"], "v": round(eq, 2)})

    def group(key_fn: Any) -> list[dict[str, Any]]:
        g: dict[str, list[float]] = defaultdict(list)
        for t in trades:
            g[key_fn(t)].append(float(t["net"]))
        return sorted(
            (
                {
                    "key": k,
                    "trades": len(v),
                    "net": round(sum(v), 2),
                    "win_rate": round(100 * sum(1 for x in v if x > 0) / len(v), 1),
                }
                for k, v in g.items()
            ),
            key=lambda r: -r["trades"],
        )

    def hour(t: dict[str, Any]) -> int:
        return datetime.fromisoformat(str(t["open_time"])).hour

    def session(t: dict[str, Any]) -> str:
        h = hour(t)
        return (
            "Asia"
            if h < 7
            else (
                "London"
                if h < 12
                else "London/NY overlap" if h < 16 else "New York" if h < 21 else "Late"
            )
        )

    def weekday(t: dict[str, Any]) -> str:
        return _WEEKDAYS[datetime.fromisoformat(str(t["close_time"])).weekday()]

    daily: dict[str, float] = defaultdict(float)
    for t in trades:
        daily[str(t["close_time"])[:10]] += float(t["net"])
    return {
        "trades": n,
        "net": round(sum(nets), 2),
        "win_rate": round(100 * len(wins) / n, 1),
        "avg_win": round(gross_win / len(wins), 2) if wins else 0.0,
        "avg_loss": round(-gross_loss / len(losses), 2) if losses else 0.0,
        "profit_factor": round(gross_win / gross_loss, 2) if gross_loss > 0 else None,
        "expectancy": round(sum(nets) / n, 2),
        "best": round(max(nets), 2),
        "worst": round(min(nets), 2),
        "max_drawdown": round(max_dd, 2),
        "worst_losing_streak": worst,
        "long": group(lambda t: t["side"]),
        "by_symbol": group(lambda t: t["symbol"])[:12],
        "by_session": sorted(
            group(session), key=lambda r: _SESSION_ORDER.index(r["key"])
        ),
        "by_weekday": sorted(group(weekday), key=lambda r: _WEEKDAYS.index(r["key"])),
        "daily": [{"date": d, "net": round(v, 2)} for d, v in sorted(daily.items())],
        "curve": curve[-1500:],
    }


def today_utc() -> date:
    return datetime.now(UTC).date()


def direct_accounts() -> list[dict[str, Any]]:
    if _db():
        return _fetch(
            "SELECT * FROM public.connect_accounts WHERE source = 'direct' "
            "AND provider_ref IS NOT NULL"
        )
    return [dict(a) for a in _ACCOUNTS.values() if a.get("source") == "direct"]


def set_sync_state(
    account_id: str,
    status: str,
    error: str | None = None,
    *,
    history_until: datetime | None = None,
) -> None:
    if _db():
        if history_until is not None:
            _exec(
                "UPDATE public.connect_accounts SET sync_status = $1, "
                "sync_error = $2, history_synced_until = $3 WHERE id = $4",
                status,
                error,
                history_until,
                account_id,
            )
        else:
            _exec(
                "UPDATE public.connect_accounts SET sync_status = $1, "
                "sync_error = $2 WHERE id = $3",
                status,
                error,
                account_id,
            )
        return
    a = _ACCOUNTS.get(account_id)
    if a is not None:
        a.update(sync_status=status, sync_error=error)
        if history_until is not None:
            a["history_synced_until"] = history_until


# A working account is read every 3 minutes. One that fails waits longer, so a
# wrong password or a silent broker never holds up everybody else's turn.
# The robot's own terminal normally fills these journals (apply_slot_journal).
# The reader only steps in for an account no terminal has reported for a while.
_BROKER_DUE_SQL = """
SELECT * FROM public.connect_accounts
 WHERE source = 'broker' AND provider_region = 'self'
   AND sync_status IS DISTINCT FROM 'disconnected'
   AND COALESCE(last_sync_at, created_at) < $1::timestamptz - interval '30 minutes'
   AND (last_try_at IS NULL OR last_try_at < $1::timestamptz - CASE sync_status
          WHEN 'auth_failed' THEN interval '1 hour'
          WHEN 'broker_offline' THEN interval '1 hour'
          WHEN 'error' THEN interval '10 minutes'
          ELSE interval '3 minutes' END)
 ORDER BY last_try_at NULLS FIRST
 LIMIT $2
"""


def reader_due(
    limit: int = 20, *, now: datetime | None = None, every_s: int = 60
) -> list[dict[str, Any]]:
    """Direct accounts read by QuantForg's own MT5 reader, oldest sync first."""
    now = now or datetime.now(UTC)
    cutoff = now - timedelta(seconds=every_s)
    if _db():
        adopt_broker_accounts()
        rows = _fetch(_BROKER_DUE_SQL, now, limit)
        if rows:
            _exec(
                "UPDATE public.connect_accounts SET last_try_at = $1 "
                "WHERE id = ANY($2::text[])",
                now,
                [r["id"] for r in rows],
            )
        return rows + _fetch(
            "SELECT * FROM public.connect_accounts WHERE source = 'direct' "
            "AND provider_region = 'self' AND secret_enc IS NOT NULL "
            "AND (sync_status IS NULL OR sync_status <> 'auth_failed') "
            "AND (last_sync_at IS NULL OR last_sync_at < $1) "
            "ORDER BY last_sync_at NULLS FIRST LIMIT $2",
            cutoff,
            limit,
        )
    rows = [
        dict(a)
        for a in _ACCOUNTS.values()
        if a.get("source") == "direct"
        and a.get("provider_region") == "self"
        and a.get("secret_enc")
        and a.get("sync_status") != "auth_failed"
        and (a.get("last_sync_at") is None or a["last_sync_at"] < cutoff)
    ]
    rows.sort(key=lambda a: a.get("last_sync_at") or datetime.min.replace(tzinfo=UTC))
    return rows[:limit]
