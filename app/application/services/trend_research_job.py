"""Monthly walk-forward research report for the live trend strategy.

Fetches recent H1 bars, runs the walk-forward check and stores the report in
Postgres. Report only: it never changes a live setting.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.trend_research_reports (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    kind TEXT NOT NULL,
    payload JSONB NOT NULL
)
"""
_LOCKDOWN = """
DO $lock$
BEGIN
  EXECUTE 'ALTER TABLE public.trend_research_reports ENABLE ROW LEVEL SECURITY';
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.trend_research_reports FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.trend_research_reports FROM authenticated';
  END IF;
END
$lock$;
"""
KIND = "walk_forward_h1"
INTERVAL = timedelta(days=30)
_MEMORY: list[dict[str, Any]] = []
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
        execute(_CREATE)
        execute(_LOCKDOWN)
        _schema_ready = True
    return True


def latest_report() -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT created_at, payload FROM public.trend_research_reports "
            "WHERE kind = $1 ORDER BY created_at DESC LIMIT 1",
            KIND,
        )
        if not rows:
            return None
        payload = rows[0]["payload"]
        if isinstance(payload, str):
            payload = json.loads(payload)
        return {"created_at": rows[0]["created_at"].isoformat(), **payload}
    return _MEMORY[-1] if _MEMORY else None


def save_report(report: dict[str, Any]) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.trend_research_reports (kind, payload) "
            "VALUES ($1, $2::jsonb)",
            KIND,
            json.dumps(report, default=str),
        )
        execute(
            "DELETE FROM public.trend_research_reports WHERE kind = $1 AND id NOT IN "
            "(SELECT id FROM public.trend_research_reports WHERE kind = $1 "
            "ORDER BY created_at DESC LIMIT 24)",
            KIND,
        )
    else:
        _MEMORY.append({"created_at": datetime.now(UTC).isoformat(), **report})


def run_walk_forward(fetch: Any | None = None) -> dict[str, Any]:
    """Fetch ~5000 H1 bars, run the check, store and return the report."""
    from app.domain.institutional_trading.trend_following.walk_forward import (
        walk_forward,
    )

    if fetch is None:
        from app.application.services.trend_signal_feed import _twelve_fetch

        fetch = _twelve_fetch
    bars = list(fetch("H1", 5000))
    report = walk_forward(bars, timeframe="H1")
    save_report(report)
    logger.info("trend_walk_forward_report", verdict=report.get("verdict"))
    return report


def due(now: datetime | None = None) -> bool:
    now = now or datetime.now(UTC)
    last = latest_report()
    if not last:
        return True
    try:
        at = datetime.fromisoformat(str(last["created_at"]))
    except ValueError:
        return True
    return now - at >= INTERVAL


async def research_loop() -> None:
    """Background task: check once a day, run when a month has passed."""
    import asyncio

    await asyncio.sleep(600)  # let the app settle after a deploy
    while True:
        try:
            if await asyncio.to_thread(due):
                await asyncio.to_thread(run_walk_forward)
        except Exception as exc:
            logger.warning("trend_walk_forward_failed", error=type(exc).__name__)
        await asyncio.sleep(24 * 3600)
