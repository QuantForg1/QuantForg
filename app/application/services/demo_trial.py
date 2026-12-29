"""3-day free robot trial on DEMO accounts.

Rules:
• One trial per customer, ever; it starts when the customer presses Start.
• It lets the robot trade only accounts that MT5 itself reports as demo or
  contest (``trade_mode``); a live account still needs a paid plan. Callers
  that do not know the account type never get the trial.
• Owner switch ``QF_DEMO_TRIAL`` in Admin (default on); turning it off stops
  new trials and existing ones at once.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

TRIAL_DAYS = 3

_CREATE = """
CREATE TABLE IF NOT EXISTS public.demo_trials (
    user_id TEXT PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);
ALTER TABLE public.demo_trials ENABLE ROW LEVEL SECURITY
"""
_MEM: dict[str, dict[str, Any]] = {}
_schema_ready = False


class TrialError(ValueError):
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


def enabled() -> bool:
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = trend_setting("QF_DEMO_TRIAL")
    except Exception:
        raw = os.environ.get("QF_DEMO_TRIAL")
    return str(raw if raw is not None else "on").strip().lower() not in {
        "0",
        "false",
        "off",
        "no",
    }


def _row(user_id: str) -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT started_at, expires_at FROM public.demo_trials WHERE user_id = $1",
            user_id,
        )
        return dict(rows[0]) if rows else None
    return _MEM.get(user_id)


def status(user_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    row = _row(user_id)
    on = enabled()
    if row is None:
        return {
            "state": "available" if on else "off",
            "days": TRIAL_DAYS,
            "enabled": on,
        }
    exp = row["expires_at"]
    active = on and exp > now
    return {
        "state": "active" if active else "ended",
        "started_at": row["started_at"].isoformat(),
        "expires_at": exp.isoformat(),
        "days_left": (
            max(0, (exp - now).days + (1 if (exp - now).seconds else 0))
            if active
            else 0
        ),
        "hours_left": (
            max(0, int((exp - now).total_seconds() // 3600)) if active else 0
        ),
        "days": TRIAL_DAYS,
        "enabled": on,
    }


def start(user_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    if not enabled():
        raise TrialError("The free demo trial is not available right now.")
    now = now or datetime.now(UTC)
    if _row(user_id) is not None:
        raise TrialError("You have already used your free demo trial.")
    exp = now + timedelta(days=TRIAL_DAYS)
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "INSERT INTO public.demo_trials (user_id, started_at, expires_at) "
            "VALUES ($1, $2, $3) ON CONFLICT DO NOTHING RETURNING user_id",
            user_id,
            now,
            exp,
        )
        if not rows:
            raise TrialError("You have already used your free demo trial.")
    else:
        _MEM[user_id] = {"started_at": now, "expires_at": exp}
    logger.info("demo_trial_started", user_id=user_id)
    return status(user_id, now=now)


def demo_trial_active(user_id: str, *, now: datetime | None = None) -> bool:
    try:
        return bool(status(user_id, now=now)["state"] == "active")
    except Exception:
        logger.warning("demo_trial_read_failed")
        return False
