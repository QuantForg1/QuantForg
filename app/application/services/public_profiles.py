"""Public trader profiles with read-only, broker-sourced statistics.

A trader chooses a handle and one linked account. The public page shows
percentages (return, drawdown, win rate) computed from that account's closed
trades, never balances or money unless the trader allows it. Numbers from
the QuantForg Connect EA are marked verified; uploaded statements are not.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

HANDLE_RE = re.compile(r"^[a-z0-9](?:[a-z0-9_]{1,22}[a-z0-9])$")
RESERVED = {
    "admin",
    "quantforg",
    "support",
    "official",
    "team",
    "help",
    "api",
    "www",
    "root",
    "owner",
}
WINDOW_DAYS = 90
VERIFIED_SYNC = timedelta(hours=24)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.public_profiles (
    user_id TEXT PRIMARY KEY,
    handle TEXT NOT NULL UNIQUE,
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    account_id TEXT,
    show_money BOOLEAN NOT NULL DEFAULT FALSE,
    bio TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.public_profiles ENABLE ROW LEVEL SECURITY
"""
_MEM: dict[str, dict[str, Any]] = {}
_schema_ready = False


class ProfileError(ValueError):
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
    _MEM.clear()


def clean_handle(raw: str) -> str:
    h = (raw or "").strip().lower().lstrip("@")
    if not HANDLE_RE.match(h):
        raise ProfileError(
            "Use 3 to 24 letters, numbers or _ (not at the start or end)."
        )
    if h in RESERVED or "quantforg" in h:
        raise ProfileError("That name is reserved. Choose another.")
    return h


def get_settings(user_id: str) -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT handle, enabled, account_id, show_money, bio "
            "FROM public.public_profiles WHERE user_id = $1",
            user_id,
        )
        return dict(rows[0]) if rows else None
    r = _MEM.get(user_id)
    return dict(r) if r else None


def _owner_of(handle: str) -> str | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT user_id FROM public.public_profiles WHERE handle = $1", handle
        )
        return str(rows[0]["user_id"]) if rows else None
    return next((u for u, r in _MEM.items() if r["handle"] == handle), None)


def save_settings(user_id: str, raw: dict[str, Any]) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    handle = clean_handle(str(raw.get("handle") or ""))
    owner = _owner_of(handle)
    if owner and owner != user_id:
        raise ProfileError("That name is taken. Choose another.")
    account_id = raw.get("account_id") or None
    if account_id and qc.get_account(user_id, str(account_id)) is None:
        raise ProfileError("Choose one of your linked accounts.")
    enabled = bool(raw.get("enabled"))
    if enabled and not account_id:
        raise ProfileError("Choose the account to show before going public.")
    bio = (str(raw.get("bio") or "").strip() or None) if raw.get("bio") else None
    if bio and len(bio) > 280:
        raise ProfileError("Keep the bio under 280 characters.")
    row = {
        "handle": handle,
        "enabled": enabled,
        "account_id": account_id,
        "show_money": bool(raw.get("show_money")),
        "bio": bio,
    }
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.public_profiles (user_id, handle, enabled, "
            "account_id, show_money, bio, updated_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, NOW()) ON CONFLICT (user_id) DO UPDATE "
            "SET handle = EXCLUDED.handle, enabled = EXCLUDED.enabled, "
            "account_id = EXCLUDED.account_id, show_money = EXCLUDED.show_money, "
            "bio = EXCLUDED.bio, updated_at = NOW()",
            user_id,
            handle,
            enabled,
            account_id,
            row["show_money"],
            bio,
        )
    else:
        _MEM[user_id] = row
    return row


def _identity(user_id: str) -> dict[str, Any]:
    if not _db():
        return {"name": None, "avatar_url": None, "joined": None}
    from app.infrastructure.persistence.direct_postgres import fetch

    rows = fetch(
        "SELECT p.full_name, p.avatar_url, u.created_at, u.display_name "
        "FROM public.users u LEFT JOIN user_profiles p ON p.user_id = u.id "
        "WHERE u.id::text = $1",
        user_id,
    )
    if not rows:
        return {"name": None, "avatar_url": None, "joined": None}
    r = rows[0]
    avatar = (
        r["avatar_url"]
        if r["avatar_url"] and str(r["avatar_url"]).startswith("/api/")
        else None
    )
    return {
        "name": r["full_name"] or r["display_name"],
        "avatar_url": avatar,
        "joined": r["created_at"].date().isoformat() if r["created_at"] else None,
    }


def public_stats(
    trades: list[dict[str, Any]], balance: float | None, show_money: bool
) -> dict[str, Any]:
    """Percent-based stats. Start balance = current balance minus the window's
    net result, so deposits after the window start do not inflate returns."""
    ordered = sorted(trades, key=lambda t: str(t["close_time"]))
    nets = [float(t.get("net") or 0) for t in ordered]
    total = sum(nets)
    start = (balance - total) if balance else None
    base = start if start and start > 0 else None
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x < 0]
    eq = peak = dd = 0.0
    curve: list[dict[str, Any]] = []
    monthly: dict[str, float] = {}
    for t, n in zip(ordered, nets, strict=True):
        eq += n
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        if base:
            curve.append(
                {"t": str(t["close_time"])[:10], "v": round(100 * eq / base, 2)}
            )
        monthly[str(t["close_time"])[:7]] = monthly.get(str(t["close_time"])[:7], 0) + n
    gross_loss = -sum(losses)
    out: dict[str, Any] = {
        "trades": len(nets),
        "win_rate": round(100 * len(wins) / len(nets), 1) if nets else None,
        "profit_factor": round(sum(wins) / gross_loss, 2) if gross_loss > 0 else None,
        "return_pct": round(100 * total / base, 2) if base else None,
        "max_drawdown_pct": round(100 * dd / (base + peak), 2) if base else None,
        "monthly_pct": (
            [
                {"month": m, "pct": round(100 * v / base, 2)}
                for m, v in sorted(monthly.items())
            ]
            if base
            else []
        ),
        "curve": curve[-400:],
    }
    if show_money:
        out["net"] = round(total, 2)
    return out


def public_profile(
    handle: str, *, now: datetime | None = None
) -> dict[str, Any] | None:
    from app.application.services import qf_connect as qc, trader_habits as th

    now = now or datetime.now(UTC)
    h = (handle or "").strip().lower()
    user_id = _owner_of(h)
    if user_id is None:
        return None
    s = get_settings(user_id)
    if not s or not s["enabled"] or not s.get("account_id"):
        return None
    acc = qc._raw_account(str(s["account_id"]))
    if acc is None or str(acc.get("user_id")) != user_id:
        return None
    pub = qc._public_account(acc)
    trades = qc.list_trades(user_id, account_id=pub["id"], days=WINDOW_DAYS)
    last = pub.get("last_sync_at")
    verified = bool(
        pub["source"] in ("ea", "direct")
        and last
        and now - datetime.fromisoformat(str(last)) < VERIFIED_SYNC
    )
    overview = th.overview(user_id, now=now)
    ident = _identity(user_id)
    return {
        "handle": h,
        "name": ident["name"],
        "avatar_url": ident["avatar_url"],
        "joined": ident["joined"],
        "bio": s.get("bio"),
        "account": {
            "type": pub["trade_mode"] or "unknown",
            "broker": pub.get("company"),
            "currency": pub.get("currency") if s["show_money"] else None,
            "source": pub["source"],
            "verified": verified,
            "last_sync_at": last,
        },
        "window_days": WINDOW_DAYS,
        "stats": public_stats(trades, pub.get("balance"), bool(s["show_money"])),
        "discipline": {
            "average_30d": overview["average_30d"],
            "streak": overview["streak"],
            "best_streak": overview["best_streak"],
        },
    }
