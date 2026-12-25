"""Profile photos stored in Postgres.

Photos are resized in the browser (512 px square, ~30-80 KB) before upload,
so a small bytea row per user is simpler and more reliable than an external
bucket. Served publicly by GET /profile/avatar/{user_id}?v=<version>.
"""

from __future__ import annotations

import os
import time
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

MAX_BYTES = 2 * 1024 * 1024

_CREATE = """
CREATE TABLE IF NOT EXISTS public.user_avatars (
    user_id TEXT PRIMARY KEY,
    content BYTEA NOT NULL,
    content_type TEXT NOT NULL,
    version BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.user_avatars ENABLE ROW LEVEL SECURITY
"""
_MEM: dict[str, dict[str, Any]] = {}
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
        _schema_ready = True
    return True


def reset_for_tests() -> None:
    _MEM.clear()


def public_path(user_id: str, version: int) -> str:
    return f"/api/v1/profile/avatar/{user_id}?v={version}"


def save(user_id: str, content: bytes, content_type: str) -> int:
    """Store the photo and return its version (milliseconds)."""
    if len(content) > MAX_BYTES:
        raise ValueError("Photo is too large")
    version = int(time.time() * 1000)
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.user_avatars "
            "(user_id, content, content_type, version, updated_at) "
            "VALUES ($1, $2, $3, $4, NOW()) ON CONFLICT (user_id) DO UPDATE SET "
            "content = EXCLUDED.content, content_type = EXCLUDED.content_type, "
            "version = EXCLUDED.version, updated_at = NOW()",
            user_id,
            content,
            content_type,
            version,
        )
    else:
        _MEM[user_id] = {
            "content": content,
            "content_type": content_type,
            "version": version,
        }
    logger.info("avatar_saved", user_id=user_id, size=len(content))
    return version


def load(user_id: str) -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT content, content_type, version FROM public.user_avatars "
            "WHERE user_id = $1",
            user_id,
        )
        return dict(rows[0]) if rows else None
    return _MEM.get(user_id)


def remove(user_id: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute("DELETE FROM public.user_avatars WHERE user_id = $1", user_id)
        execute(
            "UPDATE user_profiles SET avatar_url = NULL, avatar_path = NULL "
            "WHERE user_id::text = $1",
            user_id,
        )
    else:
        _MEM.pop(user_id, None)
