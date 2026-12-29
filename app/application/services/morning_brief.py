"""QuantForg AI morning brief: one gold outlook per trading day before London.

Generated at 06:30 UTC on weekdays from the same live snapshot the assistant
uses (price, M15/H1/H4, levels, pivots, drivers, calendar), stored in
Postgres and shown on the dashboard. Optionally sent to linked Telegram
customers when the owner switches ``QF_MORNING_BRIEF_TELEGRAM`` on.
"""

from __future__ import annotations

import os
from datetime import UTC, date, datetime
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.ai_daily_briefs (
    brief_date DATE PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    content TEXT NOT NULL,
    price_at NUMERIC
);
ALTER TABLE public.ai_daily_briefs ENABLE ROW LEVEL SECURITY
"""
PROMPT = (
    "Write today's gold (XAUUSD) morning brief for QuantForg customers, before "
    "the London open. Use only the live data. Structure: a one-line bold "
    "bottom line; '### Where gold is' (price, trend on M15/H1/H4); '### Levels "
    "to watch' (nearest support and resistance, yesterday's high and low, "
    "today's pivot); '### Today's events' (high-impact calendar items with UTC "
    "times, or say there are none); '### Drivers' (dollar, real yields, "
    "positioning, one line each when available); '### Two scenarios' (bullish "
    "and bearish, each with what would confirm and what invalidates it). "
    "Under 220 words. End with: not financial advice."
)
_MEMORY: dict[str, dict[str, Any]] = {}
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


def latest() -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT brief_date, created_at, content, price_at "
            "FROM public.ai_daily_briefs ORDER BY brief_date DESC LIMIT 1"
        )
        if not rows:
            return None
        r = rows[0]
        return {
            "date": str(r["brief_date"]),
            "created_at": r["created_at"].isoformat(),
            "content": r["content"],
            "price_at": float(r["price_at"]) if r.get("price_at") is not None else None,
        }
    if not _MEMORY:
        return None
    return _MEMORY[max(_MEMORY)]


def save(day: str, content: str, price: float | None) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.ai_daily_briefs (brief_date, content, price_at) "
            "VALUES ($1::date, $2, $3) ON CONFLICT (brief_date) DO UPDATE SET "
            "content = EXCLUDED.content, price_at = EXCLUDED.price_at, "
            "created_at = NOW()",
            # asyncpg needs a date object for a DATE parameter, not a string.
            date.fromisoformat(day),
            content,
            price,
        )
    else:
        _MEMORY[day] = {
            "date": day,
            "created_at": datetime.now(UTC).isoformat(),
            "content": content,
            "price_at": price,
        }


def exists(day: str) -> bool:
    item = latest()
    return bool(item and item.get("date") == day)


def _deps() -> tuple[Any, Any]:
    """Market feed + news service, built the same way the routers build them."""
    from app.application.services.public_market_feed import PublicMarketFeedService
    from app.presentation.dependencies.intelligence import (
        get_news_intelligence,
        get_provider_registry,
    )
    from app.presentation.dependencies.mt5 import get_mt5_adapter, get_mt5_market_data
    from core.config import get_settings

    feed = PublicMarketFeedService(market_data=get_mt5_market_data())
    registry = get_provider_registry(get_settings(), get_mt5_adapter())
    return feed, get_news_intelligence(registry)


async def generate(
    now: datetime | None = None, *, client: Any = None
) -> dict[str, Any]:
    from app.application.services import market_assistant as ma
    from core.config import get_settings

    now = now or datetime.now(UTC)
    feed, news = _deps()
    snapshot = dict(await ma.cached_market_snapshot(feed=feed, news=news))
    client = client or ma.assistant_client(get_settings())
    result = await ma.chat(
        client=client, history=[], message=PROMPT, images=[], snapshot=snapshot
    )
    quote = snapshot.get("quote") or {}
    price = None
    if quote.get("bid") is not None and quote.get("ask") is not None:
        price = round((float(quote["bid"]) + float(quote["ask"])) / 2, 2)
    day = now.date().isoformat()
    save(day, str(result["answer"]), price)
    logger.info("morning_brief_saved", day=day)
    _maybe_telegram(str(result["answer"]))
    return latest() or {}


def _maybe_telegram(content: str) -> None:
    from app.application.services.trend_settings_store import trend_setting

    if (trend_setting("QF_MORNING_BRIEF_TELEGRAM") or "").strip().lower() not in {
        "on",
        "true",
        "1",
        "yes",
    }:
        return
    try:
        from app.application.services import customer_telegram as ct

        plain = content.replace("### ", "").replace("**", "")
        text = "QuantForg AI morning brief\n\n" + plain[:3500]
        for _user, chat_id in ct._recipients():
            ct.send_message(chat_id, text)
        from app.application.services.web_push_service import push_to_paid

        first = next((ln for ln in plain.splitlines() if ln.strip()), "")
        push_to_paid("QuantForg AI morning brief", first[:140], "/dashboard")
    except Exception as exc:
        logger.warning("morning_brief_telegram_failed", error=type(exc).__name__)


async def brief_loop() -> None:
    """Weekdays from 06:30 UTC: one brief per day."""
    import asyncio

    await asyncio.sleep(1200)
    while True:
        now = datetime.now(UTC)
        try:
            due = now.weekday() < 5 and (now.hour, now.minute) >= (6, 30)
            if due and not await asyncio.to_thread(exists, now.date().isoformat()):
                await generate(now)
        except Exception as exc:
            logger.warning("morning_brief_failed", error=type(exc).__name__)
        await asyncio.sleep(900)
