"""First-week onboarding emails (day 1, 3 and 7 after sign-up).

* Only verified, active customers; never owner/admin accounts.
* Each email names the customer's real next step from ``activation.status``.
* Day 3 and day 7 are skipped once every first step is done.
* Category ``product``: the customer can switch them off in Settings or with
  the one-click unsubscribe link.
* One send per customer per stage, ever (idempotency key in email_messages).
* Windows are bounded (day 1 = 1-3 days old, day 3 = 3-6, day 7 = 7-10), so
  turning this on never emails older customers in a burst.
* Owner switch ``QF_LIFECYCLE_EMAILS`` in Admin (default on).
"""

from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

STAGES: list[tuple[str, float, float]] = [
    ("lifecycle_day1", 1.0, 3.0),
    ("lifecycle_day3", 3.0, 6.0),
    ("lifecycle_day7", 7.0, 10.0),
]
SITE = "https://www.quantforg.com"


def enabled() -> bool:
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = trend_setting("QF_LIFECYCLE_EMAILS")
    except Exception:
        raw = os.environ.get("QF_LIFECYCLE_EMAILS")
    return str(raw if raw is not None else "on").strip().lower() not in {
        "0",
        "false",
        "off",
        "no",
    }


def stage_for(age_days: float) -> str | None:
    for key, lo, hi in STAGES:
        if lo <= age_days < hi:
            return key
    return None


def build_context(name: str, st: dict[str, Any], trial_on: bool) -> dict[str, Any]:
    goal_label = next(
        (g["label"] for g in st.get("goals", []) if g["key"] == st.get("goal")), ""
    )
    nxt = st.get("next") or {}
    ctx: dict[str, Any] = {
        "name": name,
        "goal_label": goal_label,
        "done": st.get("done", 0),
        "total": st.get("total", 0),
        "trial_on": trial_on,
    }
    if nxt:
        ctx.update(
            next_title=nxt["title"],
            next_detail=nxt["detail"],
            next_url=f"{SITE}{nxt['href']}",
        )
    return ctx


def should_send(stage: str, st: dict[str, Any]) -> bool:
    if stage == "lifecycle_day1":
        return True
    return not st.get("complete")


def _candidates(now: datetime) -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        fetch,
    )

    if os.environ.get("PYTEST_CURRENT_TEST") or not direct_postgres_available():
        return []
    rows = fetch(
        """
        SELECT u.id::text AS id, u.email, COALESCE(u.display_name, '') AS name,
               u.created_at
          FROM public.users u
          JOIN auth.users a ON a.id = u.auth_user_id
         WHERE a.email_confirmed_at IS NOT NULL
           AND lower(coalesce(u.role::text, 'user')) NOT IN ('owner', 'admin')
           AND lower(coalesce(u.status::text, 'active')) = 'active'
           AND u.email IS NOT NULL
           AND u.created_at BETWEEN $1::timestamptz - interval '10 days'
                                AND $1::timestamptz - interval '1 day'
        """,
        now,
    )
    return [dict(r) for r in rows]


async def run_once(now: datetime | None = None) -> dict[str, int]:
    from app.application.services import activation, demo_trial
    from app.application.services.email import sender

    now = now or datetime.now(UTC)
    sent = skipped = 0
    if not enabled():
        return {"sent": 0, "skipped": 0}
    users = await asyncio.to_thread(_candidates, now)
    trial_on = demo_trial.enabled()
    for u in users:
        age = (now - u["created_at"]).total_seconds() / 86400.0
        stage = stage_for(age)
        if not stage:
            continue
        st = await asyncio.to_thread(activation.status, u["id"])
        if not should_send(stage, st):
            skipped += 1
            continue
        first = (u["name"] or "").split(" ")[0]
        result = await sender.send(
            stage,
            u["email"],
            build_context(first, st, trial_on),
            user_id=u["id"],
            idempotency_key=f"{stage}:{u['id']}",
        )
        if result.status == "sent":
            sent += 1
        else:
            skipped += 1
    if sent:
        logger.info("lifecycle_emails_sent", sent=sent, skipped=skipped)
    return {"sent": sent, "skipped": skipped}


async def lifecycle_loop() -> None:
    """Every hour, between 07:00 and 19:00 UTC (daytime across Africa/Europe)."""
    await asyncio.sleep(1200)
    while True:
        now = datetime.now(UTC)
        try:
            if 7 <= now.hour < 19:
                await run_once(now)
        except Exception as exc:
            logger.warning("lifecycle_email_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(3600)
