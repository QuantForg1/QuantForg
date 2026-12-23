"""Phone/desktop push notifications for customers (Web Push).

The VAPID key pair is created by the server on first use and kept in
Postgres (row-level security on, no client access); the private key never
leaves the backend. Subscriptions are removed when the browser reports them
gone (404/410).
"""

from __future__ import annotations

import os
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

SUBJECT = "https://www.quantforg.com"
_CREATE = """
CREATE TABLE IF NOT EXISTS public.web_push_keys (
    id SMALLINT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    public_key TEXT NOT NULL,
    private_key TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS public.web_push_subscriptions (
    endpoint TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_ok_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS web_push_subscriptions_user
    ON public.web_push_subscriptions (user_id);
ALTER TABLE public.web_push_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.web_push_subscriptions ENABLE ROW LEVEL SECURITY
"""
_LOCKDOWN = """
DO $lock$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.web_push_keys FROM anon';
    EXECUTE 'REVOKE ALL ON TABLE public.web_push_subscriptions FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.web_push_keys FROM authenticated';
    EXECUTE 'REVOKE ALL ON TABLE public.web_push_subscriptions FROM authenticated';
  END IF;
END
$lock$;
"""
_MEM_KEYS: dict[str, str] = {}
_MEM_SUBS: dict[str, dict[str, Any]] = {}
_schema_ready = False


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
    _MEM_KEYS.clear()
    _MEM_SUBS.clear()


def _keys() -> tuple[str, str]:
    """(private, public). Created once, atomically, on first use."""
    from app.infrastructure.notifications.web_push import generate_vapid_keys

    if _db():
        from app.infrastructure.persistence.direct_postgres import execute, fetch

        rows = fetch("SELECT private_key, public_key FROM public.web_push_keys")
        if not rows:
            priv, pub = generate_vapid_keys()
            execute(
                "INSERT INTO public.web_push_keys (id, public_key, private_key) "
                "VALUES (1, $1, $2) ON CONFLICT (id) DO NOTHING",
                pub,
                priv,
            )
            rows = fetch("SELECT private_key, public_key FROM public.web_push_keys")
        return str(rows[0]["private_key"]), str(rows[0]["public_key"])
    if not _MEM_KEYS:
        priv, pub = generate_vapid_keys()
        _MEM_KEYS.update(private=priv, public=pub)
    return _MEM_KEYS["private"], _MEM_KEYS["public"]


def public_key() -> str:
    return _keys()[1]


def subscribe(user_id: str, sub: dict[str, Any]) -> None:
    endpoint = str(sub.get("endpoint") or "")
    keys = sub.get("keys") or {}
    p256dh, auth = str(keys.get("p256dh") or ""), str(keys.get("auth") or "")
    if not endpoint.startswith("https://") or not p256dh or not auth:
        raise ValueError("invalid subscription")
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.web_push_subscriptions "
            "(endpoint, user_id, p256dh, auth) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (endpoint) DO UPDATE SET user_id = EXCLUDED.user_id, "
            "p256dh = EXCLUDED.p256dh, auth = EXCLUDED.auth",
            endpoint,
            user_id,
            p256dh,
            auth,
        )
    else:
        _MEM_SUBS[endpoint] = {
            "endpoint": endpoint,
            "user_id": user_id,
            "p256dh": p256dh,
            "auth": auth,
        }


def unsubscribe(user_id: str, endpoint: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "DELETE FROM public.web_push_subscriptions WHERE endpoint = $1 "
            "AND user_id = $2",
            endpoint,
            user_id,
        )
    elif _MEM_SUBS.get(endpoint, {}).get("user_id") == user_id:
        _MEM_SUBS.pop(endpoint, None)


def count_for(user_id: str) -> int:
    return len(_subs(user_id))


def _subs(user_id: str | None = None) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        if user_id is None:
            rows = fetch("SELECT * FROM public.web_push_subscriptions")
        else:
            rows = fetch(
                "SELECT * FROM public.web_push_subscriptions WHERE user_id = $1",
                user_id,
            )
        return [dict(r) for r in rows]
    return [s for s in _MEM_SUBS.values() if user_id is None or s["user_id"] == user_id]


def _drop(endpoint: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "DELETE FROM public.web_push_subscriptions WHERE endpoint = $1", endpoint
        )
    else:
        _MEM_SUBS.pop(endpoint, None)


def _send_one(sub: dict[str, Any], message: dict[str, Any], post: Any = None) -> bool:
    from app.infrastructure.notifications.web_push import build_request

    priv, pub = _keys()
    url, headers, body = build_request(
        sub, message, private_b64=priv, public_b64=pub, subject=SUBJECT
    )
    try:
        if post is None:
            import httpx

            post = httpx.post
        r = post(url, headers=headers, content=body, timeout=10.0)
        code = int(getattr(r, "status_code", 0))
    except Exception as exc:
        logger.warning("web_push_failed", error=type(exc).__name__)
        return False
    if code in (404, 410):
        _drop(str(sub["endpoint"]))
        return False
    return 200 <= code < 300


def push_to_user(
    user_id: str, title: str, body: str, url: str = "/dashboard", *, post: Any = None
) -> int:
    msg = {"title": title, "body": body, "url": url}
    return sum(1 for s in _subs(user_id) if _send_one(s, msg, post))


def push_to_paid(title: str, body: str, url: str = "/dashboard") -> int:
    """Every subscribed customer with an active plan (same truth as billing)."""
    from app.application.services.customer_telegram import _has_paid_access

    sent = 0
    msg = {"title": title, "body": body, "url": url}
    for s in _subs():
        if _has_paid_access(str(s["user_id"])) and _send_one(s, msg):
            sent += 1
    logger.info("web_push_broadcast", sent=sent)
    return sent
