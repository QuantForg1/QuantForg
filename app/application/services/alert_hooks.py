"""Personal webhook for TradingView (or any tool) alerts.

The trader pastes their private URL into a TradingView alert. Each alert
is forwarded to their Telegram and phone and kept in a short history. It
never opens, closes or changes a trade.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

MAX_BODY = 4000
RATE_PER_MIN = 30
KEEP = 100

_CREATE = """
CREATE TABLE IF NOT EXISTS public.alert_hooks (
    user_id TEXT PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.alert_hooks ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.alert_hook_events (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS alert_hook_events_user_time
    ON public.alert_hook_events (user_id, received_at DESC);
ALTER TABLE public.alert_hook_events ENABLE ROW LEVEL SECURITY
"""
_MEM_HOOKS: dict[str, str] = {}  # token_hash -> user_id
_MEM_EVENTS: list[dict[str, Any]] = []
_RATE: dict[str, list[float]] = {}
_schema_ready = False


class HookError(ValueError):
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
    _MEM_HOOKS.clear()
    _MEM_EVENTS.clear()
    _RATE.clear()


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def has_hook(user_id: str) -> bool:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return bool(
            fetch("SELECT 1 FROM public.alert_hooks WHERE user_id = $1", user_id)
        )
    return user_id in _MEM_HOOKS.values()


def create_or_rotate(user_id: str) -> str:
    """New secret token (shown once); the old URL stops working."""
    token = "qfh_" + secrets.token_urlsafe(24)
    h = _hash(token)
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.alert_hooks (user_id, token_hash) VALUES ($1, $2) "
            "ON CONFLICT (user_id) DO UPDATE SET token_hash = EXCLUDED.token_hash, "
            "created_at = NOW()",
            user_id,
            h,
        )
    else:
        for k in [k for k, v in _MEM_HOOKS.items() if v == user_id]:
            _MEM_HOOKS.pop(k)
        _MEM_HOOKS[h] = user_id
    return token


def delete(user_id: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute("DELETE FROM public.alert_hooks WHERE user_id = $1", user_id)
    else:
        for k in [k for k, v in _MEM_HOOKS.items() if v == user_id]:
            _MEM_HOOKS.pop(k)


def user_for_token(token: str) -> str | None:
    if not token.startswith("qfh_") or len(token) > 80:
        return None
    h = _hash(token)
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch("SELECT user_id FROM public.alert_hooks WHERE token_hash = $1", h)
        return str(rows[0]["user_id"]) if rows else None
    return _MEM_HOOKS.get(h)


def parse(raw: bytes) -> tuple[str, str]:
    """(title, body) from TradingView's plain text or JSON alert message."""
    text = raw[:MAX_BODY].decode("utf-8", errors="replace").strip()
    if not text:
        raise HookError("Empty alert")
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, dict):
        title = str(
            data.get("title")
            or " ".join(
                str(data[k]) for k in ("ticker", "action", "side") if data.get(k)
            )
            or "TradingView alert"
        )
        body = str(data.get("message") or data.get("text") or "")
        extras = [
            f"{k}: {data[k]}"
            for k in ("ticker", "price", "close", "interval", "time")
            if data.get(k) is not None and str(data[k]) not in title + body
        ]
        body = "\n".join(x for x in [body, *extras] if x)
        return title[:120], (body or title)[:1500]
    first, _, rest = text.partition("\n")
    return first[:120], (rest.strip() or first)[:1500]


def _rate_ok(user_id: str, now: float) -> bool:
    hits = [t for t in _RATE.get(user_id, []) if now - t < 60]
    if len(hits) >= RATE_PER_MIN:
        _RATE[user_id] = hits
        return False
    hits.append(now)
    _RATE[user_id] = hits
    return True


def receive(token: str, raw: bytes, *, now: float | None = None) -> dict[str, Any]:
    user_id = user_for_token(token)
    if user_id is None:
        raise LookupError("unknown hook")
    if not _rate_ok(user_id, now or time.monotonic()):
        raise HookError("Too many alerts. Limit is 30 a minute.")
    title, body = parse(raw)
    ev = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "title": title,
        "body": body,
        "received_at": datetime.now(UTC),
    }
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.alert_hook_events (id, user_id, title, body) "
            "VALUES ($1, $2, $3, $4)",
            ev["id"],
            user_id,
            title,
            body,
        )
        execute(
            "DELETE FROM public.alert_hook_events WHERE user_id = $1 AND id NOT IN "
            "(SELECT id FROM public.alert_hook_events WHERE user_id = $1 "
            "ORDER BY received_at DESC LIMIT $2)",
            user_id,
            KEEP,
        )
    else:
        _MEM_EVENTS.insert(0, ev)
        del _MEM_EVENTS[KEEP * 10 :]
    _deliver(user_id, title, body)
    return {"ok": True}


def events(user_id: str, limit: int = 30) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT id, title, body, received_at FROM public.alert_hook_events "
            "WHERE user_id = $1 ORDER BY received_at DESC LIMIT $2",
            user_id,
            limit,
        )
    else:
        rows = [e for e in _MEM_EVENTS if e["user_id"] == user_id][:limit]
    return [
        {
            "id": r["id"],
            "title": r["title"],
            "body": r["body"],
            "received_at": r["received_at"].isoformat(),
        }
        for r in rows
    ]


def _deliver(user_id: str, title: str, body: str) -> None:
    try:
        from app.application.services.web_push_service import push_to_user

        push_to_user(user_id, title, body[:180], "/notifications")
    except Exception as exc:
        logger.warning("hook_push_failed", error=type(exc).__name__)
    try:
        from app.application.services import customer_telegram as ct
        from app.application.services.price_alerts import _linked_chat

        st = ct.status(user_id)
        if st.get("linked") and st.get("alerts_enabled"):
            for _uid, chat_id in _linked_chat(user_id):
                ct.send_message(chat_id, f"🔔 {title}\n{body}")
    except Exception as exc:
        logger.warning("hook_telegram_failed", error=type(exc).__name__)
