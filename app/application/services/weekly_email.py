"""Weekly customer email: the robot's week, the plan status and one link.

Sent on Mondays to active users with a paid plan (same entitlement truth as
billing/me) who have not unsubscribed. Off until the owner switches
``QF_WEEKLY_EMAIL`` on in the Admin Portal. Every email carries a one-click
unsubscribe link (HMAC-signed, no login needed).
"""

from __future__ import annotations

import hashlib
import hmac
import html
import os
from datetime import UTC, datetime
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.weekly_email_state (
    user_id TEXT PRIMARY KEY,
    unsubscribed BOOLEAN NOT NULL DEFAULT FALSE,
    last_sent_week TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.weekly_email_state ENABLE ROW LEVEL SECURITY
"""
_MEMORY: dict[str, dict[str, Any]] = {}
_schema_ready = False
SITE = "https://www.quantforg.com"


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


def enabled() -> bool:
    from app.application.services.trend_settings_store import trend_setting

    return (trend_setting("QF_WEEKLY_EMAIL") or "").strip().lower() in {
        "on",
        "true",
        "1",
        "yes",
    }


def _secret() -> bytes:
    from core.config import get_settings

    s = get_settings().secret_key
    getter = getattr(s, "get_secret_value", None)
    raw = str(getter() if callable(getter) else (s or "qf"))
    return hashlib.sha256(("weekly-email:" + raw).encode()).digest()


def unsubscribe_token(user_id: str) -> str:
    return hmac.new(_secret(), user_id.encode(), hashlib.sha256).hexdigest()[:32]


def verify_unsubscribe(user_id: str, token: str) -> bool:
    return hmac.compare_digest(unsubscribe_token(user_id), (token or "")[:32])


def unsubscribe(user_id: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.weekly_email_state (user_id, unsubscribed) "
            "VALUES ($1, TRUE) ON CONFLICT (user_id) DO UPDATE SET "
            "unsubscribed = TRUE, updated_at = NOW()",
            user_id,
        )
    else:
        _MEMORY.setdefault(user_id, {})["unsubscribed"] = True


def week_key(now: datetime) -> str:
    y, w, _ = now.isocalendar()
    return f"{y}-W{w:02d}"


def compose(
    *, name: str, perf: dict[str, Any], user_id: str, now: datetime
) -> tuple[str, str]:
    """Subject and HTML. Only numbers from the public track record."""
    week = perf.get("last_7_days") or {}
    trades = int(week.get("trades") or 0)
    if trades:
        wins = int(week.get("wins") or 0)
        net = week.get("net_pnl_usd")
        line = (
            f"The robot closed <b>{trades}</b> gold trade{'s' if trades != 1 else ''} "
            f"this week: <b>{wins}</b> won, {trades - wins} did not."
        )
        if net is not None:
            line += f" Net on the reference account: <b>${float(net):,.2f}</b>."
    else:
        line = (
            "The robot opened no trades this week: it waits until its conditions "
            "and your risk limits allow a trade. Quiet weeks are normal."
        )
    unsub = (
        f"{SITE}/api/v1/notifications/weekly-email/unsubscribe?u={user_id}"
        f"&t={unsubscribe_token(user_id)}"
    )
    subject = f"Your QuantForg week ({now.strftime('%d %b')})"
    body = f"""<div style="font-family:Arial,sans-serif;max-width:560px;color:#0b1220">
<h2 style="margin:0 0 12px">Hello {html.escape(name or 'trader')},</h2>
<p>{line}</p>
<p>See every trade, your account and this week's gold outlook from QuantForg AI on your
dashboard.</p>
<p><a href="{SITE}/dashboard" style="background:#14d2dc;color:#04121a;padding:10px 16px;
border-radius:8px;text-decoration:none;font-weight:bold">Open QuantForg</a></p>
<p style="font-size:12px;color:#5b6474">Trading involves risk. Past results do not
guarantee future results. This is not financial advice.<br>
<a href="{unsub}" style="color:#5b6474">Stop these weekly emails</a></p>
</div>"""
    return subject, body


def weekly_context(*, name: str, perf: dict[str, Any], now: datetime) -> dict[str, Any]:
    """Template data for ``trading_weekly_summary`` (public track record only)."""
    week = perf.get("last_7_days") or {}
    start = now.fromordinal(now.toordinal() - 7)
    return {
        "name": name,
        "trades": int(week.get("trades") or 0),
        "wins": int(week.get("wins") or 0),
        "net_pnl_usd": week.get("net_pnl_usd"),
        "week_label": f"{start.strftime('%d %b')} to {now.strftime('%d %b')}",
    }


def _recipients() -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import fetch

    rows = fetch(
        "SELECT u.id::text AS id, u.email, COALESCE(u.display_name, '') AS name "
        "FROM public.users u LEFT JOIN public.weekly_email_state s "
        "ON s.user_id = u.id::text "
        "WHERE lower(u.status) = 'active' AND u.email IS NOT NULL "
        "AND COALESCE(s.unsubscribed, FALSE) = FALSE"
    )
    return [dict(r) for r in rows]


def _paid(user_id: str) -> bool:
    try:
        from uuid import UUID

        from app.application.services.entitlements import check_trading_entitlement

        return bool(check_trading_entitlement(user_id=UUID(user_id)).allowed)
    except Exception:
        return False


async def send_weekly(now: datetime | None = None) -> int:
    """Send this week's email to eligible customers once. Returns count."""
    now = now or datetime.now(UTC)
    if not enabled() or not _db():
        return 0
    import asyncio

    from app.application.services.email.sender import send as send_email
    from app.application.services.public_performance import (
        build_public_performance,
    )
    from app.infrastructure.persistence.direct_postgres import execute, fetch

    perf = await asyncio.to_thread(build_public_performance)
    wk = week_key(now)
    sent_rows = await asyncio.to_thread(
        fetch,
        "SELECT user_id FROM public.weekly_email_state WHERE last_sent_week = $1",
        wk,
    )
    already = {str(r["user_id"]) for r in sent_rows}
    sent = 0
    for user in await asyncio.to_thread(_recipients):
        uid = str(user["id"])
        if uid in already or not await asyncio.to_thread(_paid, uid):
            continue
        result = await send_email(
            "trading_weekly_summary",
            str(user["email"]),
            weekly_context(name=str(user.get("name") or ""), perf=perf, now=now),
            user_id=uid,
            idempotency_key=f"weekly:{uid}:{wk}",
        )
        if result.status == "failed":
            logger.warning("weekly_email_send_failed", error=result.reason[:80])
            continue
        if result.status == "skipped" and result.reason != "duplicate":
            continue
        await asyncio.to_thread(
            execute,
            "INSERT INTO public.weekly_email_state (user_id, last_sent_week) "
            "VALUES ($1, $2) ON CONFLICT (user_id) DO UPDATE SET "
            "last_sent_week = EXCLUDED.last_sent_week, updated_at = NOW()",
            uid,
            wk,
        )
        sent += 1
    logger.info("weekly_email_sent", sent=sent, week=wk)
    return sent


async def weekly_loop() -> None:
    """Every hour: on Monday from 06:00 UTC, send once per week."""
    import asyncio

    await asyncio.sleep(900)
    while True:
        now = datetime.now(UTC)
        try:
            if now.weekday() == 0 and now.hour >= 6:
                await send_weekly(now)
        except Exception as exc:
            logger.warning("weekly_email_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(3600)
