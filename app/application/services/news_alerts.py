"""High-impact news alerts: 'NFP in 15 minutes'.

Reads the configured economic calendar (``ECONOMIC_CALENDAR_FEED_URL``), and
every minute sends one phone notification (and a Telegram message when the
customer linked Telegram) to customers who turned news alerts on, a set number
of minutes before a high-impact event for the currencies they follow.

Each (user, event) pair is sent once. Nothing is sent when the calendar feed
is not configured or is down; events are never invented.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

DEFAULT_MINUTES = 15
ALLOWED_MINUTES = (5, 15, 30, 60)
DEFAULT_CURRENCIES = ("USD",)
ALLOWED_CURRENCIES = ("USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "CNY")

_CREATE = """
CREATE TABLE IF NOT EXISTS public.news_alert_prefs (
    user_id TEXT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    minutes_before INTEGER NOT NULL DEFAULT 15,
    currencies TEXT NOT NULL DEFAULT 'USD',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.news_alert_prefs ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.news_alerts_sent (
    user_id TEXT NOT NULL,
    event_key TEXT NOT NULL,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, event_key)
);
ALTER TABLE public.news_alerts_sent ENABLE ROW LEVEL SECURITY
"""
_PREFS: dict[str, dict[str, Any]] = {}
_SENT: set[tuple[str, str]] = set()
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
    _PREFS.clear()
    _SENT.clear()


# --------------------------------------------------------------- calendar


def _calendar() -> Any:
    from app.infrastructure.news.configured_feed import ConfiguredHttpEconomicCalendar

    return ConfiguredHttpEconomicCalendar(
        url=os.environ.get("ECONOMIC_CALENDAR_FEED_URL", "")
    )


def _parse(raw: str) -> datetime | None:
    try:
        when = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


def is_high(impact: str) -> bool:
    return impact.strip().lower() in {"high", "3", "high impact", "red"}


def upcoming_events(
    *,
    days: int = 7,
    high_only: bool = False,
    now: datetime | None = None,
    calendar: Any = None,
) -> list[dict[str, Any]]:
    """Events from yesterday to ``days`` ahead, oldest first."""
    now = now or datetime.now(UTC)
    cal = calendar or _calendar()
    try:
        events = cal.list_events(limit=400, as_of=now)
    except Exception as exc:
        logger.warning("news_calendar_failed", error=type(exc).__name__)
        return []
    start, end = now - timedelta(days=1), now + timedelta(days=days)
    out: list[dict[str, Any]] = []
    for e in events:
        when = _parse(e.scheduled_at)
        if when is None or not (start <= when <= end):
            continue
        if high_only and not is_high(e.impact):
            continue
        out.append(
            {
                "id": e.id,
                "title": e.title,
                "country": e.country.upper(),
                "impact": e.impact,
                "high": is_high(e.impact),
                "scheduled_at": when.astimezone(UTC).isoformat(),
                "forecast": e.forecast or None,
                "previous": e.previous or None,
                "actual": e.actual or None,
            }
        )
    out.sort(key=lambda r: r["scheduled_at"])
    return out


# ------------------------------------------------------------------ prefs


def _norm_currencies(values: list[str] | None) -> list[str]:
    picked = [c.strip().upper() for c in (values or []) if c and c.strip()]
    kept = [c for c in ALLOWED_CURRENCIES if c in picked]
    return kept or list(DEFAULT_CURRENCIES)


def get_prefs(user_id: str) -> dict[str, Any]:
    row: dict[str, Any] | None
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT enabled, minutes_before, currencies FROM public.news_alert_prefs "
            "WHERE user_id = $1",
            user_id,
        )
        row = dict(rows[0]) if rows else None
    else:
        row = _PREFS.get(user_id)
    if not row:
        return {
            "enabled": False,
            "minutes_before": DEFAULT_MINUTES,
            "currencies": list(DEFAULT_CURRENCIES),
            "allowed_minutes": list(ALLOWED_MINUTES),
            "allowed_currencies": list(ALLOWED_CURRENCIES),
        }
    cur = row.get("currencies")
    cur_list = cur.split(",") if isinstance(cur, str) else list(cur or [])
    return {
        "enabled": bool(row.get("enabled")),
        "minutes_before": int(row.get("minutes_before") or DEFAULT_MINUTES),
        "currencies": _norm_currencies(cur_list),
        "allowed_minutes": list(ALLOWED_MINUTES),
        "allowed_currencies": list(ALLOWED_CURRENCIES),
    }


def set_prefs(
    user_id: str,
    *,
    enabled: bool,
    minutes_before: int = DEFAULT_MINUTES,
    currencies: list[str] | None = None,
) -> dict[str, Any]:
    if minutes_before not in ALLOWED_MINUTES:
        raise ValueError("minutes_before must be one of 5, 15, 30 or 60")
    cur = _norm_currencies(currencies)
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.news_alert_prefs (user_id, enabled, minutes_before, "
            "currencies, updated_at) VALUES ($1, $2, $3, $4, NOW()) "
            "ON CONFLICT (user_id) DO UPDATE SET enabled = EXCLUDED.enabled, "
            "minutes_before = EXCLUDED.minutes_before, "
            "currencies = EXCLUDED.currencies, "
            "updated_at = NOW()",
            user_id,
            enabled,
            minutes_before,
            ",".join(cur),
        )
    else:
        _PREFS[user_id] = {
            "enabled": enabled,
            "minutes_before": minutes_before,
            "currencies": ",".join(cur),
        }
    return get_prefs(user_id)


def _subscribers() -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT user_id, minutes_before, currencies FROM public.news_alert_prefs "
            "WHERE enabled = TRUE"
        )
        return [dict(r) for r in rows]
    return [
        {"user_id": uid, **row} for uid, row in _PREFS.items() if row.get("enabled")
    ]


def _claim(user_id: str, event_key: str) -> bool:
    """True the first time only: one alert per user per event."""
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "INSERT INTO public.news_alerts_sent (user_id, event_key) VALUES ($1, $2) "
            "ON CONFLICT DO NOTHING RETURNING user_id",
            user_id,
            event_key,
        )
        return bool(rows)
    key = (user_id, event_key)
    if key in _SENT:
        return False
    _SENT.add(key)
    return True


# ------------------------------------------------------------------ sends


def format_alert(event: dict[str, Any], minutes: int) -> tuple[str, str]:
    title = f"{event['country']} news in {minutes} min: {event['title']}"
    parts = []
    if event.get("forecast"):
        parts.append(f"forecast {event['forecast']}")
    if event.get("previous"):
        parts.append(f"previous {event['previous']}")
    body = "High-impact event. Spreads can widen and gold can move fast" + (
        f" ({', '.join(parts)})." if parts else "."
    )
    return title, body


def due(
    *, now: datetime | None = None, calendar: Any = None
) -> list[tuple[str, dict[str, Any], int]]:
    """(user_id, event, minutes_before) pairs whose alert time has come."""
    now = now or datetime.now(UTC)
    subs = _subscribers()
    if not subs:
        return []
    events = upcoming_events(days=1, high_only=True, now=now, calendar=calendar)
    out: list[tuple[str, dict[str, Any], int]] = []
    for s in subs:
        minutes = int(s.get("minutes_before") or DEFAULT_MINUTES)
        raw = s.get("currencies") or ",".join(DEFAULT_CURRENCIES)
        wanted = set(_norm_currencies(raw.split(",") if isinstance(raw, str) else raw))
        for e in events:
            if e["country"] not in wanted:
                continue
            when = datetime.fromisoformat(e["scheduled_at"])
            lead = (when - now).total_seconds()
            # Window: from `minutes` before the event until 2 minutes before it.
            if 120 <= lead <= minutes * 60:
                out.append((str(s["user_id"]), e, minutes))
    return out


def run_once(*, now: datetime | None = None, calendar: Any = None) -> int:
    sent = 0
    for user_id, event, minutes in due(now=now, calendar=calendar):
        key = f"{event['scheduled_at']}|{event['country']}|{event['title']}"[:240]
        if not _claim(user_id, key):
            continue
        title, body = format_alert(event, minutes)
        _deliver(user_id, title, body)
        sent += 1
    if sent:
        logger.info("news_alerts_sent", count=sent)
    return sent


def _deliver(user_id: str, title: str, body: str) -> None:
    try:
        from app.application.services.web_push_service import push_to_user

        push_to_user(user_id, title, body, "/economic-calendar")
    except Exception as exc:
        logger.warning("news_alert_push_failed", error=type(exc).__name__)
    try:
        from app.application.services import customer_telegram as ct
        from app.application.services.price_alerts import _linked_chat

        st = ct.status(user_id)
        if st.get("linked") and st.get("alerts_enabled"):
            for _uid, chat_id in _linked_chat(user_id):
                ct.send_message(chat_id, f"{title}\n{body}")
    except Exception as exc:
        logger.warning("news_alert_telegram_failed", error=type(exc).__name__)


async def news_alerts_loop() -> None:
    import asyncio

    await asyncio.sleep(90)
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception as exc:
            logger.warning("news_alerts_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(60)
