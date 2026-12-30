"""MT5 servers proven by real customer logins.

Every time MT5 accepts a customer's login on our worker, the broker and exact
server name are recorded. The server list then shows those names as
Verified, so the next customer of that broker picks a server that is known
to work. Only names MT5 itself accepted are stored; nothing is guessed.
"""

from __future__ import annotations

import os
import time
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.broker_verified_servers (
    broker_slug TEXT NOT NULL,
    server TEXT NOT NULL,
    server_key TEXT NOT NULL,
    environment TEXT NOT NULL,
    logins INTEGER NOT NULL DEFAULT 1,
    first_verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (broker_slug, server_key)
);
ALTER TABLE public.broker_verified_servers ENABLE ROW LEVEL SECURITY
"""
_ready = False
_CACHE: dict[str, Any] = {"at": 0.0, "rows": {}}
_TTL = 300.0


def server_key(name: str) -> str:
    return "".join(str(name or "").lower().split())


def _db() -> bool:
    global _ready
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
    )

    if not direct_postgres_available():
        return False
    if not _ready:
        for stmt in _CREATE.strip().split(";"):
            if stmt.strip():
                execute(stmt)
        _ready = True
    return True


def record(broker_slug: str, server: str, environment: str) -> None:
    """Store a server MT5 accepted. Never raises."""
    slug = (broker_slug or "").strip().lower()
    name = " ".join(str(server or "").split())
    env = (environment or "").strip().lower()
    if not slug or not name or env not in {"demo", "live"}:
        return
    try:
        if not _db():
            return
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.broker_verified_servers "
            "(broker_slug, server, server_key, environment) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (broker_slug, server_key) DO UPDATE SET "
            "logins = public.broker_verified_servers.logins + 1, "
            "environment = EXCLUDED.environment, last_verified_at = NOW()",
            slug,
            name,
            server_key(name),
            env,
        )
        _CACHE["at"] = 0.0
    except Exception:
        logger.warning("verified_server_record_failed")


def _all() -> dict[str, list[dict[str, Any]]]:
    now = time.monotonic()
    if now - float(_CACHE["at"]) < _TTL:
        return dict(_CACHE["rows"])
    rows: dict[str, list[dict[str, Any]]] = {}
    try:
        if _db():
            from app.infrastructure.persistence.direct_postgres import fetch

            for r in fetch(
                "SELECT broker_slug, server, environment, logins, last_verified_at "
                "FROM public.broker_verified_servers ORDER BY logins DESC, server"
            ):
                rows.setdefault(str(r["broker_slug"]), []).append(
                    {
                        "name": str(r["server"]),
                        "environment": str(r["environment"]),
                        "logins": int(r["logins"]),
                        "verified_at": r["last_verified_at"].isoformat(),
                    }
                )
    except Exception:
        logger.warning("verified_server_read_failed")
        return {}
    _CACHE.update(at=now, rows=rows)
    return dict(rows)


def for_broker(broker_slug: str) -> list[dict[str, Any]]:
    return list(_all().get((broker_slug or "").strip().lower(), []))


def verified_slugs() -> dict[str, set[str]]:
    """slug -> environments with at least one customer login MT5 accepted."""
    return {s: {r["environment"] for r in rows} for s, rows in _all().items()}
