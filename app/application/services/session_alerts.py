"""Trading session alerts: 'London opens in 15 minutes'.

Customers pick the sessions they trade (Tokyo, London, New York) and how many
minutes before the open they want a reminder. Each reminder is sent once per
session per day by phone notification and, when linked, Telegram. Opening
times follow each city's own clock, so daylight saving is handled. No
reminders on weekends. The message adds the day's high-impact news count
from the economic calendar when the calendar is available.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from core.logging import get_logger

logger = get_logger(__name__)

SESSIONS: dict[str, dict[str, Any]] = {
    "tokyo": {"label": "Tokyo", "tz": "Asia/Tokyo", "open": time(9, 0)},
    "london": {"label": "London", "tz": "Europe/London", "open": time(8, 0)},
    "newyork": {"label": "New York", "tz": "America/New_York", "open": time(8, 0)},
}
DEFAULT_SESSIONS = ("london", "newyork")
ALLOWED_MINUTES = (0, 5, 15, 30, 60)
DEFAULT_MINUTES = 15

_CREATE = """
CREATE TABLE IF NOT EXISTS public.session_alert_prefs (
    user_id TEXT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    sessions TEXT NOT NULL DEFAULT 'london,newyork',
    minutes_before INTEGER NOT NULL DEFAULT 15,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS public.session_alerts_sent (
    user_id TEXT NOT NULL,
    session_key TEXT NOT NULL,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, session_key)
);
ALTER TABLE public.session_alert_prefs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.session_alerts_sent ENABLE ROW LEVEL SECURITY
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


def _norm_sessions(values: Any) -> list[str]:
    raw = values.split(",") if isinstance(values, str) else list(values or [])
    picked = [str(v).strip().lower() for v in raw if str(v).strip()]
    return [s for s in SESSIONS if s in picked]


def open_at(session: str, day: datetime) -> datetime:
    """The UTC open time of ``session`` on the calendar date of ``day`` (local)."""
    info = SESSIONS[session]
    tz = ZoneInfo(info["tz"])
    local_day = day.astimezone(tz).date()
    return datetime.combine(local_day, info["open"], tzinfo=tz).astimezone(UTC)


def get_prefs(user_id: str) -> dict[str, Any]:
    row: dict[str, Any] | None = None
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT enabled, sessions, minutes_before FROM public.session_alert_prefs "
            "WHERE user_id = $1",
            user_id,
        )
        row = dict(rows[0]) if rows else None
    else:
        row = _PREFS.get(user_id)
    if row is None:
        return {
            "enabled": False,
            "sessions": list(DEFAULT_SESSIONS),
            "minutes_before": DEFAULT_MINUTES,
            "options": _options(),
        }
    return {
        "enabled": bool(row["enabled"]),
        "sessions": _norm_sessions(row["sessions"]),
        "minutes_before": int(row["minutes_before"]),
        "options": _options(),
    }


def _options() -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "sessions": [
            {
                "id": key,
                "label": info["label"],
                "opens_utc": open_at(key, now).strftime("%H:%M"),
            }
            for key, info in SESSIONS.items()
        ],
        "minutes": list(ALLOWED_MINUTES),
    }


def set_prefs(
    user_id: str, *, enabled: bool, sessions: list[str], minutes_before: int
) -> dict[str, Any]:
    picked = _norm_sessions(sessions)
    if enabled and not picked:
        raise ValueError("Pick at least one session")
    if minutes_before not in ALLOWED_MINUTES:
        raise ValueError("Unsupported reminder time")
    csv = ",".join(picked)
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.session_alert_prefs "
            "(user_id, enabled, sessions, minutes_before) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (user_id) DO UPDATE SET enabled = EXCLUDED.enabled, "
            "sessions = EXCLUDED.sessions, minutes_before = EXCLUDED.minutes_before, "
            "updated_at = NOW()",
            user_id,
            enabled,
            csv,
            minutes_before,
        )
    else:
        _PREFS[user_id] = {
            "enabled": enabled,
            "sessions": csv,
            "minutes_before": minutes_before,
        }
    return get_prefs(user_id)


def _subscribers() -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return [
            dict(r)
            for r in fetch(
                "SELECT user_id, sessions, minutes_before "
                "FROM public.session_alert_prefs WHERE enabled = TRUE"
            )
        ]
    return [{"user_id": u, **r} for u, r in _PREFS.items() if r.get("enabled")]


def _claim(user_id: str, key: str) -> bool:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return bool(
            fetch(
                "INSERT INTO public.session_alerts_sent (user_id, session_key) "
                "VALUES ($1, $2) ON CONFLICT DO NOTHING RETURNING user_id",
                user_id,
                key,
            )
        )
    if (user_id, key) in _SENT:
        return False
    _SENT.add((user_id, key))
    return True


def due(*, now: datetime | None = None) -> list[tuple[str, str, int, datetime]]:
    """(user_id, session, minutes_before, open_utc) reminders due now."""
    now = now or datetime.now(UTC)
    out: list[tuple[str, str, int, datetime]] = []
    for s in _subscribers():
        minutes = int(s.get("minutes_before") or 0)
        for session in _norm_sessions(s.get("sessions")):
            opens = open_at(session, now + timedelta(minutes=minutes))
            if opens.astimezone(ZoneInfo(SESSIONS[session]["tz"])).weekday() >= 5:
                continue
            remind = opens - timedelta(minutes=minutes)
            # Fire within a 3-minute window after the reminder time.
            if remind <= now < remind + timedelta(minutes=3):
                out.append((str(s["user_id"]), session, minutes, opens))
    return out


def _news_today(now: datetime) -> int | None:
    try:
        from app.application.services.news_alerts import upcoming_events

        day = now.date()
        return sum(
            1
            for e in upcoming_events(days=1, high_only=True, now=now)
            if datetime.fromisoformat(e["scheduled_at"]).date() == day
            and e["country"] == "USD"
        )
    except Exception:
        return None


def format_alert(session: str, minutes: int, news_count: int | None) -> tuple[str, str]:
    label = SESSIONS[session]["label"]
    title = f"{label} opens now" if minutes == 0 else f"{label} opens in {minutes} min"
    body = "Gold liquidity and volatility usually pick up at the open."
    if news_count:
        body += (
            f" {news_count} high-impact USD "
            f"event{'s' if news_count != 1 else ''} today:"
            " check the calendar before you trade."
        )
    elif news_count == 0:
        body += " No high-impact USD news on the calendar today."
    return title, body


def run_once(*, now: datetime | None = None) -> int:
    now = now or datetime.now(UTC)
    items = due(now=now)
    if not items:
        return 0
    news = _news_today(now)
    sent = 0
    for user_id, session, minutes, opens in items:
        key = f"{session}|{opens.date().isoformat()}"
        if not _claim(user_id, key):
            continue
        title, body = format_alert(session, minutes, news)
        _deliver(user_id, title, body)
        sent += 1
    if sent:
        logger.info("session_alerts_sent", count=sent)
    return sent


def _deliver(user_id: str, title: str, body: str) -> None:
    try:
        from app.application.services.web_push_service import push_to_user

        push_to_user(user_id, title, body, "/economic-calendar")
    except Exception as exc:
        logger.warning("session_alert_push_failed", error=type(exc).__name__)
    try:
        from app.application.services import customer_telegram as ct
        from app.application.services.price_alerts import _linked_chat

        st = ct.status(user_id)
        if st.get("linked") and st.get("alerts_enabled"):
            for _uid, chat_id in _linked_chat(user_id):
                ct.send_message(chat_id, f"🕗 {title}\n{body}")
    except Exception as exc:
        logger.warning("session_alert_telegram_failed", error=type(exc).__name__)


async def session_alerts_loop() -> None:
    import asyncio

    await asyncio.sleep(100)
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception as exc:
            logger.warning("session_alerts_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(60)
