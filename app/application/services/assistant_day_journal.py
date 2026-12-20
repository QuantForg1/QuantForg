"""Per-user journal of today's AI analyses (UTC day).

Each finished answer stores its bottom line, so the next question or chart
screenshot is analysed in the light of what the assistant already said today
("this morning I saw support at 4,310; price is now testing it").
Postgres when configured, otherwise in memory. Only the user's own entries are
ever returned.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime
from threading import Lock
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

MAX_PER_DAY = 12
_MAX_TEXT = 400

_CREATE = """
CREATE TABLE IF NOT EXISTS public.assistant_daily_notes (
    id BIGSERIAL PRIMARY KEY,
    user_key TEXT NOT NULL,
    day DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    question TEXT NOT NULL,
    bottom_line TEXT NOT NULL,
    had_chart BOOLEAN NOT NULL DEFAULT FALSE,
    price NUMERIC
);
CREATE INDEX IF NOT EXISTS assistant_daily_notes_user_day
    ON public.assistant_daily_notes (user_key, day, created_at);
"""

_LOCKDOWN = """
DO $lock$
BEGIN
  EXECUTE 'ALTER TABLE public.assistant_daily_notes ENABLE ROW LEVEL SECURITY';
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.assistant_daily_notes FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.assistant_daily_notes FROM authenticated';
  END IF;
END
$lock$;
"""

_BOLD = re.compile(r"\*\*(.+?)\*\*")


def bottom_line(answer: str) -> str:
    """First meaningful line of an answer, markdown stripped."""
    for raw in (answer or "").splitlines():
        line = raw.strip().lstrip("#").strip()
        if not line:
            continue
        line = _BOLD.sub(r"\1", line).strip("*_ -")
        if line:
            return line[:_MAX_TEXT]
    return ""


class AssistantDayJournal:
    def __init__(self, *, memory_only: bool | None = None) -> None:
        if memory_only is None:
            memory_only = bool(os.environ.get("PYTEST_CURRENT_TEST"))
        self._memory_only = memory_only
        self._schema_ready = False
        self._lock = Lock()
        self._memory: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def _db(self) -> bool:
        if self._memory_only:
            return False
        try:
            from app.infrastructure.persistence.direct_postgres import (
                direct_postgres_available,
                execute,
            )

            if not direct_postgres_available():
                return False
            if not self._schema_ready:
                execute(_CREATE)
                execute(_LOCKDOWN)
                self._schema_ready = True
            return True
        except Exception:
            logger.warning("assistant_journal_db_unavailable")
            return False

    def record(
        self,
        user_key: str,
        *,
        question: str,
        answer: str,
        had_chart: bool,
        price: float | None,
        now: datetime | None = None,
    ) -> None:
        line = bottom_line(answer)
        if not user_key or not line:
            return
        now = now or datetime.now(UTC)
        q = (question or ("Chart screenshot" if had_chart else ""))[:_MAX_TEXT]
        if self._db():
            from app.infrastructure.persistence.direct_postgres import execute

            execute(
                "INSERT INTO public.assistant_daily_notes (user_key, day, "
                "created_at, question, bottom_line, had_chart, price) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7)",
                user_key,
                now.date(),
                now,
                q,
                line,
                had_chart,
                price,
            )
            return
        with self._lock:
            key = (user_key, now.date().isoformat())
            self._memory.setdefault(key, []).append(
                {
                    "time_utc": now.strftime("%H:%M"),
                    "question": q,
                    "bottom_line": line,
                    "had_chart": had_chart,
                    "price": price,
                }
            )
            self._memory[key] = self._memory[key][-MAX_PER_DAY:]

    def today(self, user_key: str, now: datetime | None = None) -> list[dict[str, Any]]:
        now = now or datetime.now(UTC)
        if not user_key:
            return []
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT created_at, question, bottom_line, had_chart, price "
                "FROM public.assistant_daily_notes WHERE user_key = $1 AND day = $2 "
                "ORDER BY created_at DESC LIMIT $3",
                user_key,
                now.date(),
                MAX_PER_DAY,
            )
            return [
                {
                    "time_utc": r["created_at"].astimezone(UTC).strftime("%H:%M"),
                    "question": r["question"],
                    "bottom_line": r["bottom_line"],
                    "had_chart": bool(r["had_chart"]),
                    "price": float(r["price"]) if r["price"] is not None else None,
                }
                for r in reversed(rows)
            ]
        with self._lock:
            return list(self._memory.get((user_key, now.date().isoformat()), []))


_JOURNAL: AssistantDayJournal | None = None
_J_LOCK = Lock()


def get_assistant_day_journal() -> AssistantDayJournal:
    global _JOURNAL
    with _J_LOCK:
        if _JOURNAL is None:
            _JOURNAL = AssistantDayJournal()
        return _JOURNAL
