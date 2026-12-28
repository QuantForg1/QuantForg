"""Copy trading: customers mirror the QuantForg robot's XAUUSD trades.

How it works
• The robot's confirmed public signals (the same ones that reach the Signals
  channel) are recorded here as copy signals, and their lifecycle updates
  (stop moved, trade closed) update them.
• The customer runs the QuantForg Copy EA on their own MT5 terminal. It polls
  this service with a per-account key (shown once, stored as a SHA-256 hash),
  sizes each trade from the customer's own risk settings and places, moves and
  closes its own orders. QuantForg never holds the customer's trading password
  and never sends an order to the customer's broker itself.

Safety gates (all must pass before the EA may open a trade)
• Copy trading switched on by the owner (``enabled``).
• An active paid licence (same entitlement as the robot).
• The customer has not paused copying.
• Real-money accounts additionally need the owner's live switch
  (``live_enabled``, armed with the confirmation phrase) and the customer's own
  live acknowledgement with the same phrase. Demo accounts need neither.
• Per-trade risk is capped (default 1 %, max 2 % of equity), lots are never
  rounded up past the risk budget, and a daily loss limit stops new entries.
Closing or moving a stop to reduce risk is never gated.
"""

from __future__ import annotations

import hashlib
import os
import secrets
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from core.logging import get_logger

logger = get_logger(__name__)

CONFIRM_PHRASE = "I UNDERSTAND THIS USES REAL MONEY"
KEY_PREFIX = "qfcp_"
MAX_FOLLOWERS_PER_USER = 5
DEFAULT_RISK_PCT = 1.0
MAX_RISK_PCT = 2.0
MIN_RISK_PCT = 0.1
DEFAULT_DAILY_LOSS_PCT = 5.0
MAX_DAILY_LOSS_PCT = 10.0
DEFAULT_MAX_LOT = 1.0
MAX_LOT_CAP = 50.0
# A signal is only entered while fresh: no chasing old setups.
MAX_ENTRY_AGE_S = 600
SIGNAL_WINDOW = timedelta(hours=24)
COPY_SYMBOLS = frozenset({"XAUUSD"})

_CREATE = """
CREATE TABLE IF NOT EXISTS public.copy_signals (
    id TEXT PRIMARY KEY,
    signal_ref TEXT UNIQUE NOT NULL,
    robot_ticket TEXT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    entry NUMERIC NOT NULL,
    sl NUMERIC NOT NULL,
    tp NUMERIC NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    close_reason TEXT,
    test BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS copy_signals_created
    ON public.copy_signals (created_at DESC);
CREATE INDEX IF NOT EXISTS copy_signals_ticket ON public.copy_signals (robot_ticket);
ALTER TABLE public.copy_signals ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.copy_followers (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    label TEXT NOT NULL,
    key_hash TEXT UNIQUE NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    risk_pct NUMERIC NOT NULL DEFAULT 1,
    max_lot NUMERIC NOT NULL DEFAULT 1,
    daily_loss_pct NUMERIC NOT NULL DEFAULT 5,
    live_ack_at TIMESTAMPTZ,
    login TEXT,
    server TEXT,
    company TEXT,
    currency TEXT,
    trade_mode TEXT,
    balance NUMERIC,
    equity NUMERIC,
    ea_version TEXT,
    last_seen_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS copy_followers_user ON public.copy_followers (user_id);
ALTER TABLE public.copy_followers ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.copy_executions (
    id TEXT PRIMARY KEY,
    follower_id TEXT NOT NULL,
    signal_id TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    ticket TEXT,
    lots NUMERIC,
    price NUMERIC,
    message TEXT,
    at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS copy_executions_follower
    ON public.copy_executions (follower_id, at DESC);
ALTER TABLE public.copy_executions ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.copy_control (
    id INT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    live_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    changed_by TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.copy_control ENABLE ROW LEVEL SECURITY
"""

_SIGNALS: dict[str, dict[str, Any]] = {}
_FOLLOWERS: dict[str, dict[str, Any]] = {}
_EXECUTIONS: list[dict[str, Any]] = []
_CONTROL: dict[str, Any] = {"enabled": True, "live_enabled": False}
_schema_ready = False


class CopyError(ValueError):
    pass


# ------------------------------------------------------------------ storage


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


def _fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import fetch

    return [dict(r) for r in fetch(sql, *args)]


def _exec(sql: str, *args: Any) -> None:
    from app.infrastructure.persistence.direct_postgres import execute

    execute(sql, *args)


def reset_for_tests() -> None:
    _SIGNALS.clear()
    _FOLLOWERS.clear()
    _EXECUTIONS.clear()
    _CONTROL.clear()
    _CONTROL.update(enabled=True, live_enabled=False)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(v: Any) -> Any:
    return v.isoformat() if hasattr(v, "isoformat") else v


def _f(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        out = float(v)
    except (TypeError, ValueError):
        return None
    return out if out == out else None  # NaN guard


def _dt(v: Any) -> datetime | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(v))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _side(v: Any) -> str | None:
    text = str(v or "").strip().upper()
    if text in {"BUY", "LONG"}:
        return "BUY"
    if text in {"SELL", "SHORT"}:
        return "SELL"
    return None


def _symbol(v: Any) -> str:
    return "".join(ch for ch in str(v or "").upper() if ch.isalnum())


def _mode(raw: Any) -> str | None:
    text = str(raw or "").strip().lower()
    if text in ("demo", "0", "account_trade_mode_demo"):
        return "demo"
    if text in ("contest", "1", "account_trade_mode_contest"):
        return "demo"  # contest accounts hold no real money
    if text in ("real", "live", "2", "account_trade_mode_real"):
        return "real"
    return None


def valid_levels(side: str, entry: float, sl: float, tp: float) -> bool:
    """A copyable signal has a stop and target on the right sides of entry."""
    if min(entry, sl, tp) <= 0:
        return False
    if side == "BUY":
        return sl < entry < tp
    if side == "SELL":
        return tp < entry < sl
    return False


# ------------------------------------------------------------------ control


def control() -> dict[str, Any]:
    if _db():
        rows = _fetch("SELECT * FROM public.copy_control WHERE id = 1")
        if rows:
            r = rows[0]
            return {
                "enabled": bool(r["enabled"]),
                "live_enabled": bool(r["live_enabled"]),
                "changed_by": r.get("changed_by"),
                "updated_at": _iso(r.get("updated_at")),
            }
        return {"enabled": True, "live_enabled": False}
    return {
        "enabled": bool(_CONTROL.get("enabled", True)),
        "live_enabled": bool(_CONTROL.get("live_enabled", False)),
        "changed_by": _CONTROL.get("changed_by"),
        "updated_at": _iso(_CONTROL.get("updated_at")),
    }


def set_control(
    *,
    actor: str,
    enabled: bool | None = None,
    live_enabled: bool | None = None,
    confirmation_phrase: str | None = None,
) -> dict[str, Any]:
    """Owner switches. Turning real-money copying on needs the phrase."""
    current = control()
    new_enabled = current["enabled"] if enabled is None else bool(enabled)
    new_live = current["live_enabled"] if live_enabled is None else bool(live_enabled)
    arming = new_live and not current["live_enabled"]
    if arming and (confirmation_phrase or "").strip() != CONFIRM_PHRASE:
        raise CopyError(f'Type "{CONFIRM_PHRASE}" to allow real-money copying.')
    now = _now()
    if _db():
        _exec(
            "INSERT INTO public.copy_control (id, enabled, live_enabled, changed_by, "
            "updated_at) VALUES (1, $1, $2, $3, $4) ON CONFLICT (id) DO UPDATE SET "
            "enabled = EXCLUDED.enabled, live_enabled = EXCLUDED.live_enabled, "
            "changed_by = EXCLUDED.changed_by, updated_at = EXCLUDED.updated_at",
            new_enabled,
            new_live,
            actor,
            now,
        )
    else:
        _CONTROL.update(
            enabled=new_enabled, live_enabled=new_live, changed_by=actor, updated_at=now
        )
    logger.info(
        "copy_control_changed",
        enabled=new_enabled,
        live_enabled=new_live,
        actor=actor,
    )
    return control()


# ------------------------------------------------------------------ signals


def _public_signal(r: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    created = _dt(r.get("created_at")) or _now()
    age = int(((now or _now()) - created).total_seconds())
    return {
        "id": r["id"],
        "symbol": r["symbol"],
        "side": r["side"],
        "entry": _f(r.get("entry")),
        "sl": _f(r.get("sl")),
        "tp": _f(r.get("tp")),
        "status": r["status"],
        "close_reason": r.get("close_reason"),
        "test": bool(r.get("test")),
        "created_at": _iso(created),
        "closed_at": _iso(r.get("closed_at")),
        "age_s": max(0, age),
    }


def _signal_by_ref(ref: str) -> dict[str, Any] | None:
    if _db():
        rows = _fetch("SELECT * FROM public.copy_signals WHERE signal_ref = $1", ref)
        return rows[0] if rows else None
    return next((dict(s) for s in _SIGNALS.values() if s["signal_ref"] == ref), None)


def _signal_by_ticket(ticket: str) -> dict[str, Any] | None:
    if _db():
        rows = _fetch(
            "SELECT * FROM public.copy_signals WHERE robot_ticket = $1 "
            "ORDER BY created_at DESC LIMIT 1",
            ticket,
        )
        return rows[0] if rows else None
    found = [s for s in _SIGNALS.values() if s.get("robot_ticket") == ticket]
    found.sort(key=lambda s: s["created_at"], reverse=True)
    return dict(found[0]) if found else None


def get_signal(signal_id: str) -> dict[str, Any] | None:
    if _db():
        rows = _fetch("SELECT * FROM public.copy_signals WHERE id = $1", signal_id)
        return rows[0] if rows else None
    s = _SIGNALS.get(signal_id)
    return dict(s) if s else None


def open_signal(
    *,
    signal_ref: str,
    symbol: Any,
    side: Any,
    entry: Any,
    sl: Any,
    tp: Any,
    robot_ticket: str | None = None,
    test: bool = False,
) -> dict[str, Any] | None:
    """Record a confirmed signal once. Invalid or non-gold signals are ignored."""
    sym = _symbol(symbol)
    sd = _side(side)
    e, s, t = _f(entry), _f(sl), _f(tp)
    if sym not in COPY_SYMBOLS or sd is None or e is None or s is None or t is None:
        return None
    if not valid_levels(sd, e, s, t):
        return None
    existing = _signal_by_ref(signal_ref)
    if existing is not None:
        if robot_ticket and not existing.get("robot_ticket"):
            _update_signal(existing["id"], robot_ticket=robot_ticket)
            existing["robot_ticket"] = robot_ticket
        return _public_signal(existing)
    now = _now()
    row: dict[str, Any] = {
        "id": uuid4().hex[:16],
        "signal_ref": signal_ref,
        "robot_ticket": robot_ticket,
        "symbol": sym,
        "side": sd,
        "entry": e,
        "sl": s,
        "tp": t,
        "status": "open",
        "close_reason": None,
        "test": test,
        "created_at": now,
        "updated_at": now,
        "closed_at": None,
    }
    if _db():
        _exec(
            "INSERT INTO public.copy_signals (id, signal_ref, robot_ticket, symbol, "
            "side, entry, sl, tp, status, test, created_at, updated_at) VALUES "
            "($1, $2, $3, $4, $5, $6, $7, $8, 'open', $9, $10, $10) "
            "ON CONFLICT (signal_ref) DO NOTHING",
            row["id"],
            signal_ref,
            robot_ticket,
            sym,
            sd,
            Decimal(str(e)),
            Decimal(str(s)),
            Decimal(str(t)),
            test,
            now,
        )
        stored = _signal_by_ref(signal_ref)
        return _public_signal(stored) if stored else None
    _SIGNALS[row["id"]] = row
    logger.info("copy_signal_opened", signal_id=row["id"], side=sd, test=test)
    return _public_signal(row)


def _update_signal(signal_id: str, **changes: Any) -> None:
    if not changes:
        return
    changes["updated_at"] = _now()
    if _db():
        cols = list(changes)
        sets = ", ".join(f"{c} = ${i + 1}" for i, c in enumerate(cols))
        values = [
            Decimal(str(v)) if c in {"entry", "sl", "tp"} and v is not None else v
            for c, v in changes.items()
        ]
        _exec(
            f"UPDATE public.copy_signals SET {sets} WHERE id = ${len(cols) + 1}",  # noqa: S608
            *values,
            signal_id,
        )
        return
    if signal_id in _SIGNALS:
        _SIGNALS[signal_id].update(changes)


def update_levels(signal_id: str, *, sl: Any = None, tp: Any = None) -> bool:
    sig = get_signal(signal_id)
    if sig is None or sig["status"] != "open":
        return False
    new_sl = _f(sl) if sl is not None else _f(sig["sl"])
    new_tp = _f(tp) if tp is not None else _f(sig["tp"])
    if new_sl is None or new_tp is None or new_sl <= 0 or new_tp <= 0:
        return False
    # A trailed stop may pass entry (locking profit); only the target side is
    # checked so a bad update never flips the trade.
    if sig["side"] == "BUY" and not new_sl < new_tp:
        return False
    if sig["side"] == "SELL" and not new_tp < new_sl:
        return False
    if new_sl == _f(sig["sl"]) and new_tp == _f(sig["tp"]):
        return False
    _update_signal(signal_id, sl=new_sl, tp=new_tp)
    return True


def close_signal(signal_id: str, reason: str = "closed") -> bool:
    sig = get_signal(signal_id)
    if sig is None or sig["status"] != "open":
        return False
    _update_signal(
        signal_id, status="closed", close_reason=reason[:40], closed_at=_now()
    )
    logger.info("copy_signal_closed", signal_id=signal_id, reason=reason)
    return True


def recent_signals(*, include_test: bool, limit: int = 50) -> list[dict[str, Any]]:
    since = _now() - SIGNAL_WINDOW
    if _db():
        rows = _fetch(
            "SELECT * FROM public.copy_signals WHERE (created_at >= $1 OR "
            "status = 'open') AND ($2 OR NOT test) ORDER BY created_at DESC LIMIT $3",
            since,
            include_test,
            limit,
        )
    else:
        rows = [
            dict(s)
            for s in _SIGNALS.values()
            if (s["created_at"] >= since or s["status"] == "open")
            and (include_test or not s.get("test"))
        ]
        rows.sort(key=lambda s: s["created_at"], reverse=True)
        rows = rows[:limit]
    now = _now()
    return [_public_signal(r, now) for r in rows]


_CLOSE_EVENTS = {"TAKE_PROFIT": "take_profit", "STOP_LOSS": "stop_loss"}
_STOP_EVENTS = {"SL_UPDATED", "BREAKEVEN_SET", "TRAILING_STOP_UPDATED"}


def record_public_notices(notices: list[dict[str, Any]]) -> int:
    """Feed the robot's verified public signal notices into copy signals.

    Only the notices that passed the public Signals filter arrive here, so
    research, risk and rejected setups never become copy signals.
    Returns the number of copy-signal changes.
    """
    changes = 0
    for notice in notices or []:
        try:
            changes += _record_one(notice)
        except Exception:
            logger.exception("copy_notice_failed", notice_event=notice.get("event"))
    return changes


def _record_one(notice: dict[str, Any]) -> int:
    event = str(notice.get("event") or "")
    raw_fields = notice.get("fields")
    fields: dict[str, Any] = raw_fields if isinstance(raw_fields, dict) else {}
    if event == "SIGNAL_CONFIRMED":
        ref = str(notice.get("bind_signal") or notice.get("event_id") or "")
        if not ref:
            return 0
        ticket = notice.get("bind_ticket")
        existing = _signal_by_ref(ref)
        if existing is not None:
            if ticket not in (None, "") and not existing.get("robot_ticket"):
                _update_signal(existing["id"], robot_ticket=str(ticket))
            return 0
        out = open_signal(
            signal_ref=ref,
            symbol=fields.get("symbol"),
            side=fields.get("direction") or fields.get("side"),
            entry=fields.get("entry"),
            sl=fields.get("stop_loss"),
            tp=fields.get("take_profit"),
            robot_ticket=str(ticket) if ticket not in (None, "") else None,
        )
        return 1 if out else 0
    ticket = notice.get("reply_ticket") or notice.get("bind_ticket")
    if ticket in (None, ""):
        return 0
    sig = _signal_by_ticket(str(ticket))
    if sig is None:
        return 0
    if event in _STOP_EVENTS:
        return 1 if update_levels(sig["id"], sl=fields.get("stop_loss")) else 0
    if event in _CLOSE_EVENTS or event == "TRADE_CLOSED":
        return 1 if close_signal(sig["id"], _CLOSE_EVENTS.get(event, "closed")) else 0
    return 0


# ---------------------------------------------------------------- followers


def _public_follower(r: dict[str, Any]) -> dict[str, Any]:
    last = _dt(r.get("last_seen_at"))
    return {
        "id": r["id"],
        "label": r["label"],
        "enabled": bool(r.get("enabled", True)),
        "risk_pct": _f(r.get("risk_pct")) or DEFAULT_RISK_PCT,
        "max_lot": _f(r.get("max_lot")) or DEFAULT_MAX_LOT,
        "daily_loss_pct": _f(r.get("daily_loss_pct")) or DEFAULT_DAILY_LOSS_PCT,
        "live_acknowledged": r.get("live_ack_at") is not None,
        "live_ack_at": _iso(r.get("live_ack_at")),
        "login": r.get("login"),
        "server": r.get("server"),
        "company": r.get("company"),
        "currency": r.get("currency"),
        "trade_mode": r.get("trade_mode"),
        "balance": _f(r.get("balance")),
        "equity": _f(r.get("equity")),
        "ea_version": r.get("ea_version"),
        "last_seen_at": _iso(last),
        "online": bool(last and _now() - last < timedelta(minutes=2)),
        "created_at": _iso(r.get("created_at")),
    }


def _raw_follower(follower_id: str) -> dict[str, Any] | None:
    if _db():
        rows = _fetch("SELECT * FROM public.copy_followers WHERE id = $1", follower_id)
        return rows[0] if rows else None
    f = _FOLLOWERS.get(follower_id)
    return dict(f) if f else None


def _owned(user_id: str, follower_id: str) -> dict[str, Any]:
    raw = _raw_follower(follower_id)
    if raw is None or raw["user_id"] != user_id:
        raise CopyError("Copy account not found")
    return raw


def list_followers(user_id: str) -> list[dict[str, Any]]:
    if _db():
        rows = _fetch(
            "SELECT * FROM public.copy_followers WHERE user_id = $1 "
            "ORDER BY created_at",
            user_id,
        )
    else:
        rows = sorted(
            (dict(f) for f in _FOLLOWERS.values() if f["user_id"] == user_id),
            key=lambda f: f["created_at"],
        )
    return [_public_follower(r) for r in rows]


def followers_with_state(user_id: str) -> list[dict[str, Any]]:
    """Followers plus whether each one may open new copies right now."""
    out = []
    for pub in list_followers(user_id):
        raw = _raw_follower(pub["id"]) or {}
        may_open, reason, message = trade_gate(raw, pub.get("trade_mode"))
        out.append(
            {
                **pub,
                "copy_state": {
                    "allowed": may_open,
                    "reason": reason,
                    "message": message,
                },
            }
        )
    return out


def create_follower(user_id: str, label: str) -> dict[str, Any]:
    """Returns the follower and its EA key (shown once)."""
    label = " ".join((label or "").split())[:60] or "My MT5 account"
    if len(list_followers(user_id)) >= MAX_FOLLOWERS_PER_USER:
        raise CopyError(f"You can copy to up to {MAX_FOLLOWERS_PER_USER} accounts.")
    follower_id = uuid4().hex
    key = KEY_PREFIX + secrets.token_urlsafe(24)
    now = _now()
    if _db():
        _exec(
            "INSERT INTO public.copy_followers (id, user_id, label, key_hash, "
            "risk_pct, max_lot, daily_loss_pct, created_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
            follower_id,
            user_id,
            label,
            _hash(key),
            Decimal(str(DEFAULT_RISK_PCT)),
            Decimal(str(DEFAULT_MAX_LOT)),
            Decimal(str(DEFAULT_DAILY_LOSS_PCT)),
            now,
        )
    else:
        _FOLLOWERS[follower_id] = {
            "id": follower_id,
            "user_id": user_id,
            "label": label,
            "key_hash": _hash(key),
            "enabled": True,
            "risk_pct": DEFAULT_RISK_PCT,
            "max_lot": DEFAULT_MAX_LOT,
            "daily_loss_pct": DEFAULT_DAILY_LOSS_PCT,
            "live_ack_at": None,
            "created_at": now,
        }
    raw = _raw_follower(follower_id)
    assert raw is not None
    return {"follower": _public_follower(raw), "key": key}


def update_follower(
    user_id: str,
    follower_id: str,
    *,
    label: str | None = None,
    enabled: bool | None = None,
    risk_pct: float | None = None,
    max_lot: float | None = None,
    daily_loss_pct: float | None = None,
) -> dict[str, Any]:
    _owned(user_id, follower_id)
    changes: dict[str, Any] = {}
    if label is not None:
        clean = " ".join(label.split())[:60]
        if not clean:
            raise CopyError("Name cannot be empty")
        changes["label"] = clean
    if enabled is not None:
        changes["enabled"] = bool(enabled)
    if risk_pct is not None:
        if not MIN_RISK_PCT <= risk_pct <= MAX_RISK_PCT:
            raise CopyError(
                f"Risk per trade must be between {MIN_RISK_PCT}% and {MAX_RISK_PCT}%."
            )
        changes["risk_pct"] = round(float(risk_pct), 2)
    if max_lot is not None:
        if not 0.01 <= max_lot <= MAX_LOT_CAP:
            raise CopyError(f"Max lot must be between 0.01 and {MAX_LOT_CAP}.")
        changes["max_lot"] = round(float(max_lot), 2)
    if daily_loss_pct is not None:
        if not 1 <= daily_loss_pct <= MAX_DAILY_LOSS_PCT:
            raise CopyError(
                f"Daily loss limit must be between 1% and {MAX_DAILY_LOSS_PCT}%."
            )
        changes["daily_loss_pct"] = round(float(daily_loss_pct), 2)
    _set_follower(follower_id, user_id, changes)
    raw = _raw_follower(follower_id)
    assert raw is not None
    return _public_follower(raw)


def _set_follower(
    follower_id: str, user_id: str | None, changes: dict[str, Any]
) -> None:
    if not changes:
        return
    if _db():
        cols = list(changes)
        sets = ", ".join(f"{c} = ${i + 1}" for i, c in enumerate(cols))
        numeric = {"risk_pct", "max_lot", "daily_loss_pct", "balance", "equity"}
        values = [
            Decimal(str(v)) if c in numeric and v is not None else v
            for c, v in changes.items()
        ]
        where = f"id = ${len(cols) + 1}"
        args: list[Any] = [*values, follower_id]
        if user_id is not None:
            where += f" AND user_id = ${len(cols) + 2}"
            args.append(user_id)
        _exec(
            f"UPDATE public.copy_followers SET {sets} WHERE {where}",  # noqa: S608
            *args,
        )
        return
    if follower_id in _FOLLOWERS:
        _FOLLOWERS[follower_id].update(changes)


def acknowledge_live(user_id: str, follower_id: str, phrase: str) -> dict[str, Any]:
    _owned(user_id, follower_id)
    if (phrase or "").strip() != CONFIRM_PHRASE:
        raise CopyError(f'Type "{CONFIRM_PHRASE}" to allow copying on a real account.')
    now = _now()
    _set_follower(follower_id, user_id, {"live_ack_at": now})
    raw = _raw_follower(follower_id)
    assert raw is not None
    pub = _public_follower(raw)
    _email_user(
        user_id,
        "security_copy_live_confirmed",
        {
            "account": " · ".join(
                x for x in (pub["label"], pub.get("login") or "") if x
            ),
            "risk_pct": pub["risk_pct"],
            "daily_loss_pct": pub["daily_loss_pct"],
        },
        f"copy-live:{follower_id}:{now.isoformat()}",
    )
    return pub


def revoke_live(user_id: str, follower_id: str) -> dict[str, Any]:
    _owned(user_id, follower_id)
    _set_follower(follower_id, user_id, {"live_ack_at": None})
    raw = _raw_follower(follower_id)
    assert raw is not None
    return _public_follower(raw)


def rotate_key(user_id: str, follower_id: str) -> str:
    _owned(user_id, follower_id)
    key = KEY_PREFIX + secrets.token_urlsafe(24)
    _set_follower(follower_id, user_id, {"key_hash": _hash(key)})
    return key


def delete_follower(user_id: str, follower_id: str) -> None:
    _owned(user_id, follower_id)
    if _db():
        _exec(
            "DELETE FROM public.copy_followers WHERE id = $1 AND user_id = $2",
            follower_id,
            user_id,
        )
        _exec("DELETE FROM public.copy_executions WHERE follower_id = $1", follower_id)
        return
    _FOLLOWERS.pop(follower_id, None)
    _EXECUTIONS[:] = [e for e in _EXECUTIONS if e["follower_id"] != follower_id]


def _follower_by_key(key: str) -> dict[str, Any] | None:
    if not key.startswith(KEY_PREFIX):
        return None
    h = _hash(key)
    if _db():
        rows = _fetch("SELECT * FROM public.copy_followers WHERE key_hash = $1", h)
        return rows[0] if rows else None
    return next((dict(f) for f in _FOLLOWERS.values() if f["key_hash"] == h), None)


def _email_user(user_id: str, template: str, ctx: dict[str, Any], key: str) -> None:
    """Best-effort customer email; never blocks copy trading."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    try:
        from app.application.services.email.sender import send_background, user_contact

        email, name = user_contact(user_id)
        if email:
            send_background(
                template,
                email,
                {"name": name, **ctx},
                user_id=user_id,
                idempotency_key=key,
            )
    except Exception:
        logger.exception("copy_email_failed", template=template)


# --------------------------------------------------------------------- gate


def _entitled(user_id: str, environment: str) -> tuple[bool, str]:
    from app.application.services.entitlements import check_trading_entitlement

    try:
        ent = check_trading_entitlement(
            user_id=UUID(user_id),
            environment="live" if environment == "real" else "demo",
        )
    except (ValueError, TypeError):
        return False, "SUBSCRIPTION_UNVERIFIED"
    return ent.allowed, ent.reason


def trade_gate(
    follower: dict[str, Any], trade_mode: str | None
) -> tuple[bool, str, str]:
    """(may_open, reason_code, customer_message). Closing is never gated."""
    ctl = control()
    if not ctl["enabled"]:
        return False, "COPY_PAUSED", "QuantForg has paused copy trading for now."
    if not follower.get("enabled", True):
        return False, "FOLLOWER_PAUSED", "You paused copying for this account."
    if trade_mode not in ("demo", "real"):
        return False, "UNKNOWN_ACCOUNT", "Waiting for the EA to report the account."
    allowed, _reason = _entitled(follower["user_id"], trade_mode)
    if not allowed:
        return (
            False,
            "SUBSCRIPTION_REQUIRED",
            "Copy trading needs an active QuantForg plan.",
        )
    if trade_mode == "real":
        if not ctl["live_enabled"]:
            return (
                False,
                "LIVE_NOT_OPEN",
                "Real-money copying is not open yet. Demo accounts copy now.",
            )
        if follower.get("live_ack_at") is None:
            return (
                False,
                "LIVE_NOT_ACKNOWLEDGED",
                "Confirm real-money copying for this account on quantforg.com.",
            )
    return True, "OK", "Copying"


# ----------------------------------------------------------------- EA side


def _clean_text(v: Any, n: int) -> str | None:
    text = " ".join(str(v or "").replace("|", " ").split())[:n]
    return text or None


def ea_poll(key: str, account: dict[str, Any]) -> dict[str, Any]:
    """Called by the EA every few seconds. Updates the account, returns work."""
    follower = _follower_by_key((key or "").strip())
    if follower is None:
        raise PermissionError("unknown key")
    trade_mode = _mode(account.get("trade_mode"))
    changes: dict[str, Any] = {"last_seen_at": _now()}
    for col, n in (("login", 32), ("server", 80), ("company", 80), ("currency", 8)):
        val = _clean_text(account.get(col), n)
        if val:
            changes[col] = val
    if trade_mode:
        changes["trade_mode"] = trade_mode
    for col in ("balance", "equity"):
        amount = _f(account.get(col))
        if amount is not None:
            changes[col] = amount
    version = _clean_text(account.get("ea_version"), 16)
    if version:
        changes["ea_version"] = version
    # A real account the customer acknowledged earlier on another login must
    # be acknowledged again when the login changes.
    login = changes.get("login")
    if (
        login
        and follower.get("login")
        and login != follower.get("login")
        and follower.get("live_ack_at") is not None
    ):
        changes["live_ack_at"] = None
        follower["live_ack_at"] = None
    first_contact = follower.get("last_seen_at") is None
    _set_follower(follower["id"], None, changes)
    follower.update(changes)
    if first_contact:
        _email_user(
            follower["user_id"],
            "trading_copy_connected",
            {
                "account": follower.get("label"),
                "login": follower.get("login"),
                "server": follower.get("server"),
                "trade_mode": trade_mode,
            },
            f"copy-connected:{follower['id']}",
        )
    may_open, reason, message = trade_gate(follower, trade_mode)
    signals = recent_signals(include_test=trade_mode == "demo")
    return {
        "trade_allowed": may_open,
        "reason": reason,
        "message": message,
        "trade_mode": trade_mode,
        "risk_pct": _f(follower.get("risk_pct")) or DEFAULT_RISK_PCT,
        "max_lot": _f(follower.get("max_lot")) or DEFAULT_MAX_LOT,
        "daily_loss_pct": _f(follower.get("daily_loss_pct")) or DEFAULT_DAILY_LOSS_PCT,
        "max_entry_age_s": MAX_ENTRY_AGE_S,
        "signals": signals,
    }


def render_lines(poll: dict[str, Any]) -> str:
    """Pipe-separated text for the MQL5 EA (no JSON parser needed there)."""

    def num(v: Any) -> str:
        return "" if v is None else f"{float(v):.5f}".rstrip("0").rstrip(".")

    head = "|".join(
        [
            "OK",
            "1" if poll["trade_allowed"] else "0",
            poll["reason"],
            num(poll["risk_pct"]),
            num(poll["max_lot"]),
            num(poll["daily_loss_pct"]),
            str(poll["max_entry_age_s"]),
            (poll["message"] or "").replace("|", " "),
        ]
    )
    lines = [head]
    for s in poll["signals"]:
        lines.append(
            "|".join(
                [
                    "S",
                    s["id"],
                    s["symbol"],
                    s["side"],
                    num(s["entry"]),
                    num(s["sl"]),
                    num(s["tp"]),
                    s["status"],
                    str(s["age_s"]),
                ]
            )
        )
    return "\n".join(lines) + "\n"


_ACTIONS = {"open", "modify", "close", "skip", "error"}


def ea_report(key: str, body: str) -> int:
    """Lines: action|signal_id|status|ticket|lots|price|message. Returns rows saved."""
    follower = _follower_by_key((key or "").strip())
    if follower is None:
        raise PermissionError("unknown key")
    saved = 0
    for raw_line in (body or "").splitlines()[:50]:
        parts = raw_line.strip().split("|")
        if len(parts) < 3:
            continue
        action = parts[0].strip().lower()
        signal_id = parts[1].strip()[:32]
        if action not in _ACTIONS or not signal_id:
            continue
        status = (parts[2].strip().lower() or "ok")[:20]
        ticket = _clean_text(parts[3] if len(parts) > 3 else None, 32)
        lots = _f(parts[4]) if len(parts) > 4 else None
        price = _f(parts[5]) if len(parts) > 5 else None
        message = _clean_text("|".join(parts[6:]) if len(parts) > 6 else None, 200)
        row = {
            "id": uuid4().hex,
            "follower_id": follower["id"],
            "signal_id": signal_id,
            "action": action,
            "status": status,
            "ticket": ticket,
            "lots": lots,
            "price": price,
            "message": message,
            "at": _now(),
        }
        if _db():
            _exec(
                "INSERT INTO public.copy_executions (id, follower_id, signal_id, "
                "action, status, ticket, lots, price, message, at) VALUES "
                "($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)",
                row["id"],
                row["follower_id"],
                signal_id,
                action,
                status,
                ticket,
                Decimal(str(lots)) if lots is not None else None,
                Decimal(str(price)) if price is not None else None,
                message,
                row["at"],
            )
        else:
            _EXECUTIONS.append(row)
        saved += 1
    return saved


def executions(user_id: str, limit: int = 100) -> list[dict[str, Any]]:
    followers = {f["id"]: f for f in list_followers(user_id)}
    if not followers:
        return []
    if _db():
        rows = _fetch(
            "SELECT e.*, s.side, s.symbol FROM public.copy_executions e "
            "LEFT JOIN public.copy_signals s ON s.id = e.signal_id "
            "WHERE e.follower_id = ANY($1::text[]) ORDER BY e.at DESC LIMIT $2",
            list(followers),
            limit,
        )
    else:
        rows = []
        for e in sorted(_EXECUTIONS, key=lambda e: e["at"], reverse=True):
            if e["follower_id"] in followers:
                sig = _SIGNALS.get(e["signal_id"]) or {}
                rows.append({**e, "side": sig.get("side"), "symbol": sig.get("symbol")})
        rows = rows[:limit]
    return [
        {
            "id": r["id"],
            "account": followers.get(r["follower_id"], {}).get("label"),
            "follower_id": r["follower_id"],
            "signal_id": r["signal_id"],
            "symbol": r.get("symbol"),
            "side": r.get("side"),
            "action": r["action"],
            "status": r["status"],
            "ticket": r.get("ticket"),
            "lots": _f(r.get("lots")),
            "price": _f(r.get("price")),
            "message": r.get("message"),
            "at": _iso(r.get("at")),
        }
        for r in rows
    ]


# -------------------------------------------------------------------- admin


def publish_test_signal(
    *, side: str, entry: float, sl: float, tp: float
) -> dict[str, Any]:
    """Owner test: reaches DEMO accounts only, never real ones."""
    sd = _side(side)
    if sd is None or not valid_levels(sd, entry, sl, tp):
        raise CopyError("Levels must be: BUY sl < entry < tp, SELL tp < entry < sl.")
    out = open_signal(
        signal_ref=f"test:{uuid4().hex}",
        symbol="XAUUSD",
        side=sd,
        entry=entry,
        sl=sl,
        tp=tp,
        test=True,
    )
    if out is None:
        raise CopyError("Could not create the test signal")
    return out


def overview() -> dict[str, Any]:
    if _db():
        counts = _fetch(
            "SELECT count(*) AS followers, "
            "count(*) FILTER (WHERE last_seen_at > now() - interval '2 minutes') "
            "AS online, count(*) FILTER (WHERE trade_mode = 'real') AS real_accounts, "
            "count(*) FILTER (WHERE live_ack_at IS NOT NULL) AS live_acknowledged "
            "FROM public.copy_followers"
        )[0]
        stats = {k: int(v or 0) for k, v in counts.items()}
    else:
        now = _now()
        fs = list(_FOLLOWERS.values())
        stats = {
            "followers": len(fs),
            "online": sum(
                1
                for f in fs
                if (_dt(f.get("last_seen_at")) or now - timedelta(days=1))
                > now - timedelta(minutes=2)
            ),
            "real_accounts": sum(1 for f in fs if f.get("trade_mode") == "real"),
            "live_acknowledged": sum(1 for f in fs if f.get("live_ack_at")),
        }
    return {
        "control": control(),
        "stats": stats,
        "signals": recent_signals(include_test=True, limit=20),
        "confirmation_phrase": CONFIRM_PHRASE,
    }
