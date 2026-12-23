"""Customer Telegram trade alerts.

A customer links Telegram once: the app gives a one-time link
``t.me/<bot>?start=<code>``; the bot's existing inbound poll sees
``/start <code>`` in the private chat and stores the chat id. Alerts are a
customer-safe version of the robot's trade opened/closed events, sent only
to linked customers with an active subscription and only while the owner
has switched ``QF_CUSTOMER_TRADE_ALERTS`` on (Admin Portal; default off).
"""

from __future__ import annotations

import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.customer_telegram_links (
    user_id TEXT PRIMARY KEY,
    chat_id BIGINT NOT NULL,
    linked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    alerts_enabled BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS public.customer_telegram_codes (
    code TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
ALTER TABLE public.customer_telegram_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.customer_telegram_codes ENABLE ROW LEVEL SECURITY;
"""
_LOCKDOWN = """
DO $lock$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.customer_telegram_links FROM anon';
    EXECUTE 'REVOKE ALL ON TABLE public.customer_telegram_codes FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.customer_telegram_links FROM authenticated';
    EXECUTE 'REVOKE ALL ON TABLE public.customer_telegram_codes FROM authenticated';
  END IF;
END
$lock$;
"""
CODE_TTL = timedelta(minutes=30)

# In-memory fallback (tests, no database).
_LINKS: dict[str, dict[str, Any]] = {}
_CODES: dict[str, tuple[str, datetime]] = {}
_schema_ready = False
_bot_username: str | None = None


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
        execute(_LOCKDOWN)
        _schema_ready = True
    return True


def reset_for_tests() -> None:
    _LINKS.clear()
    _CODES.clear()


def _token() -> str:
    from core.config import get_settings

    secret = getattr(get_settings(), "telegram_bot_token", None)
    getter = getattr(secret, "get_secret_value", None)
    return str(getter() if callable(getter) else (secret or "")).strip()


def bot_username() -> str | None:
    """@username of the bot (cached getMe), or None when not configured."""
    global _bot_username
    if _bot_username:
        return _bot_username
    token = _token()
    if not token:
        return None
    try:
        import httpx

        r = httpx.get(f"https://api.telegram.org/bot{token}/getMe", timeout=8.0)
        name = (r.json().get("result") or {}).get("username")
        if name:
            _bot_username = str(name)
    except Exception as exc:
        logger.warning("telegram_getme_failed", error=type(exc).__name__)
    return _bot_username


def create_link_code(user_id: str, *, now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    code = secrets.token_urlsafe(12).replace("-", "").replace("_", "")[:16]
    expires = now + CODE_TTL
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute("DELETE FROM public.customer_telegram_codes WHERE expires_at < NOW()")
        execute(
            "INSERT INTO public.customer_telegram_codes (code, user_id, expires_at) "
            "VALUES ($1, $2, $3)",
            code,
            user_id,
            expires,
        )
    else:
        _CODES[code] = (user_id, expires)
    return code


def link_from_start(code: str, chat_id: int, *, now: datetime | None = None) -> bool:
    """Consume a one-time code from ``/start <code>``; True when linked."""
    now = now or datetime.now(UTC)
    code = (code or "").strip()[:32]
    if not code:
        return False
    user_id: str | None = None
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute, fetch

        rows = fetch(
            "DELETE FROM public.customer_telegram_codes WHERE code = $1 "
            "AND expires_at >= $2 RETURNING user_id",
            code,
            now,
        )
        if rows:
            user_id = str(rows[0]["user_id"])
            execute(
                "INSERT INTO public.customer_telegram_links (user_id, chat_id) "
                "VALUES ($1, $2) ON CONFLICT (user_id) DO UPDATE SET "
                "chat_id = EXCLUDED.chat_id, linked_at = NOW(), alerts_enabled = TRUE",
                user_id,
                int(chat_id),
            )
    else:
        item = _CODES.pop(code, None)
        if item and item[1] >= now:
            user_id = item[0]
            _LINKS[user_id] = {
                "chat_id": int(chat_id),
                "linked_at": now,
                "alerts_enabled": True,
            }
    return user_id is not None


def status(user_id: str) -> dict[str, Any]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT linked_at, alerts_enabled FROM public.customer_telegram_links "
            "WHERE user_id = $1",
            user_id,
        )
        row = rows[0] if rows else None
    else:
        row = _LINKS.get(user_id)
    return {
        "linked": row is not None,
        "alerts_enabled": bool(row and row.get("alerts_enabled")),
        "linked_at": (
            row["linked_at"].isoformat()
            if row and hasattr(row.get("linked_at"), "isoformat")
            else None
        ),
        "broadcast_on": broadcast_enabled(),
    }


def set_enabled(user_id: str, enabled: bool) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "UPDATE public.customer_telegram_links SET alerts_enabled = $2 "
            "WHERE user_id = $1",
            user_id,
            enabled,
        )
    elif user_id in _LINKS:
        _LINKS[user_id]["alerts_enabled"] = enabled


def unlink(user_id: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "DELETE FROM public.customer_telegram_links WHERE user_id = $1", user_id
        )
    else:
        _LINKS.pop(user_id, None)


def broadcast_enabled() -> bool:
    from app.application.services.trend_settings_store import trend_setting

    raw = (trend_setting("QF_CUSTOMER_TRADE_ALERTS") or "").strip().lower()
    return raw in {"on", "true", "1", "yes"}


def _recipients() -> list[tuple[str, int]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT user_id, chat_id FROM public.customer_telegram_links "
            "WHERE alerts_enabled = TRUE"
        )
        pairs = [(str(r["user_id"]), int(r["chat_id"])) for r in rows]
    else:
        pairs = [
            (u, int(v["chat_id"])) for u, v in _LINKS.items() if v["alerts_enabled"]
        ]
    out: list[tuple[str, int]] = []
    for user_id, chat_id in pairs:
        if _has_paid_access(user_id):
            out.append((user_id, chat_id))
    return out


def _has_paid_access(user_id: str) -> bool:
    """Same server truth as billing/me.robot_access (active plan or owner)."""
    try:
        from uuid import UUID

        from app.application.services.entitlements import check_trading_entitlement

        return bool(check_trading_entitlement(user_id=UUID(user_id)).allowed)
    except Exception:
        return False


def send_message(chat_id: int, text: str) -> bool:
    token = _token()
    if not token:
        return False
    try:
        import httpx

        r = httpx.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
            timeout=8.0,
        )
        return r.status_code == 200
    except Exception as exc:
        logger.warning("customer_telegram_send_failed", error=type(exc).__name__)
        return False


def broadcast(text: str) -> int:
    """Send to every eligible linked customer. Returns messages sent."""
    if not broadcast_enabled():
        return 0
    sent = 0
    for _user, chat_id in _recipients():
        if send_message(chat_id, text):
            sent += 1
    logger.info("customer_trade_alert_broadcast", sent=sent)
    try:
        from app.application.services.web_push_service import push_to_paid

        lines = text.splitlines()
        sent += push_to_paid(lines[0], " ".join(lines[1:2]), "/trading-journal")
    except Exception as exc:
        logger.warning("customer_push_failed", error=type(exc).__name__)
    return sent


def format_open(side: str, symbol: str, entry: Any, sl: Any, tp: Any) -> str:
    return (
        f"QuantForg robot opened a {side.upper()} on {symbol}\n"
        f"Entry {entry} | Stop {sl} | Target {tp}\n"
        "Your own robot follows your risk settings. Not financial advice."
    )


def format_close(side: str, symbol: str, entry: Any, exit_: Any, r: Any) -> str:
    result = f"{r}R" if r is not None else "closed"
    return (
        f"QuantForg robot closed the {side.upper()} on {symbol}\n"
        f"Entry {entry} -> exit {exit_} | Result {result}\n"
        "Past results do not guarantee future results."
    )
