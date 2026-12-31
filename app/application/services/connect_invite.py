"""One-time invite to connect a demo MT5 account.

Nothing here runs by itself. The owner opens Admin, sees how many people would
get it, and presses Send. Each customer gets it once, ever.

Who: confirmed, active customers with no MT5 account who switched product
emails on and got no other QuantForg product email in the last 2 days.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

TEMPLATE = "connect_invite"
QUIET_DAYS = 2
# Resend accepts a few requests a second; stay well below that.
PAUSE_SECONDS = 0.6

_AUDIENCE_SQL = """
SELECT p.id::text AS id, p.email, COALESCE(p.display_name, '') AS name,
       EXISTS (SELECT 1 FROM public.email_messages m
                WHERE m.user_id = p.id::text AND m.category = 'product'
                  AND m.status = 'sent'
                  AND m.created_at > now() - ($1::int || ' days')::interval)
         AS recent
  FROM public.users p
  JOIN auth.users a ON a.id = p.auth_user_id
 WHERE a.email_confirmed_at IS NOT NULL
   AND lower(coalesce(p.role::text, 'user')) NOT IN ('owner', 'admin')
   AND lower(coalesce(p.status::text, 'active')) = 'active'
   AND p.email IS NOT NULL
   AND NOT EXISTS (SELECT 1 FROM public.broker_accounts b WHERE b.user_id = p.id)
   AND NOT EXISTS (SELECT 1 FROM public.connect_accounts c
                    WHERE c.user_id::text = p.id::text)
   AND NOT EXISTS (SELECT 1 FROM public.email_messages m
                    WHERE m.user_id = p.id::text AND m.template_key = $2
                      AND m.status = 'sent')
 ORDER BY p.created_at DESC
 LIMIT 500
"""


def _audience() -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        fetch,
    )

    if os.environ.get("PYTEST_CURRENT_TEST") or not direct_postgres_available():
        return []
    return [dict(r) for r in fetch(_AUDIENCE_SQL, QUIET_DAYS, TEMPLATE)]


def split(
    people: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(ready now, wait a little because they just got another email)."""
    ready = [p for p in people if not p.get("recent")]
    waiting = [p for p in people if p.get("recent")]
    return ready, waiting


async def preview() -> dict[str, Any]:
    ready, waiting = split(await asyncio.to_thread(_audience))
    return {"ready": len(ready), "waiting": len(waiting), "quiet_days": QUIET_DAYS}


async def _deliver(ready: list[dict[str, Any]]) -> None:
    from app.application.services.email import sender

    sent = skipped = 0
    for i, person in enumerate(ready):
        if i:
            await asyncio.sleep(PAUSE_SECONDS)
        try:
            result = await sender.send(
                TEMPLATE,
                str(person["email"]),
                {"name": str(person["name"]).split(" ")[0]},
                user_id=str(person["id"]),
                idempotency_key=f"{TEMPLATE}:{person['id']}",
            )
            ok = result.status == "sent"
        except Exception:
            ok = False
        if ok:
            sent += 1
        else:
            skipped += 1
    logger.info("connect_invite_sent", sent=sent, skipped=skipped)


_TASKS: set[asyncio.Task[None]] = set()


async def send_now(*, expected: int) -> dict[str, Any]:
    """Send to everyone who is ready. ``expected`` is the number the owner saw;
    if more people qualify by now, nothing is sent and he is asked again.

    Emails go out in the background (paced for the provider), so the request
    returns at once instead of timing out on a long list.
    """
    ready, _ = split(await asyncio.to_thread(_audience))
    if len(ready) > expected:
        return {"sent": 0, "skipped": 0, "changed": True, "ready": len(ready)}
    if ready:
        task = asyncio.create_task(_deliver(ready), name="connect-invite")
        _TASKS.add(task)
        task.add_done_callback(_TASKS.discard)
    return {
        "sent": 0,
        "queued": len(ready),
        "skipped": 0,
        "changed": False,
        "ready": len(ready),
    }
