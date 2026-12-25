"""Weekly gold outlook, written every Monday from measured market data.

Education, not signals: key levels from the data, the week's high-impact
events and two "if / then" scenarios. Published on /weekly-outlook and sent
to customers who linked Telegram with alerts on.
"""

from __future__ import annotations

import asyncio
import json
import os
from datetime import UTC, date, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.weekly_outlooks (
    week DATE PRIMARY KEY,
    body JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.weekly_outlooks ENABLE ROW LEVEL SECURITY
"""
_MEM: dict[str, dict[str, Any]] = {}
_schema_ready = False

INSTRUCTIONS = (
    "You write QuantForg's weekly gold (XAUUSD) outlook for retail traders. "
    "Use ONLY the JSON data given (prices, levels, ATR, bias, events). Return "
    "JSON with keys en and rw (rw = the same text in natural Kinyarwanda). "
    "Each value is an object: summary (2 sentences), levels (list of up to 4 "
    "objects {label, price}), scenarios (exactly 2 short 'If price ... then "
    "watch ...' sentences, one up and one down), events (list of short strings "
    "with day and event, max 5), risk (one sentence on position size around "
    "the events). Never say buy or sell, never promise outcomes, no emoji."
)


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


def week_start(now: datetime) -> date:
    d = now.astimezone(UTC).date()
    return d - timedelta(days=d.weekday())


def _facts(snapshot: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    tfs = {t.get("timeframe"): t for t in snapshot.get("timeframes", [])}
    keep = (
        "last_close",
        "ema20",
        "ema50",
        "rsi14",
        "atr14",
        "high_last_20",
        "low_last_20",
        "trend",
        "change_last_20_bars_pct",
    )
    return {
        "quote": snapshot.get("quote"),
        "bias": snapshot.get("bias"),
        "daily_levels": snapshot.get("daily_levels"),
        "key_levels_h4": snapshot.get("key_levels_h4"),
        "key_levels_h1": snapshot.get("key_levels_h1"),
        "volatility": snapshot.get("volatility_h1"),
        "timeframes": {
            k: {f: v.get(f) for f in keep if f in v}
            for k, v in tfs.items()
            if k in ("H4", "H1")
        },
        "events": [
            {
                "when": e.get("scheduled_at"),
                "country": e.get("country"),
                "title": e.get("title"),
            }
            for e in events[:12]
        ],
    }


def _valid(part: Any) -> bool:
    return (
        isinstance(part, dict)
        and isinstance(part.get("summary"), str)
        and isinstance(part.get("scenarios"), list)
    )


async def generate(
    *,
    now: datetime | None = None,
    client: Any = None,
    snapshot: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    from app.infrastructure.ai.openai_responses import extract_output_text

    now = now or datetime.now(UTC)
    week = week_start(now)
    if snapshot is None:
        from app.application.services.telegram_coach import _snapshot

        snapshot = await _snapshot()
    try:
        from app.application.services.news_alerts import upcoming_events

        events = await asyncio.to_thread(upcoming_events, days=7, high_only=True)
    except Exception:
        events = []
    if client is None:
        from app.application.services.market_assistant import assistant_client
        from core.config.settings import get_settings

        client = assistant_client(get_settings())
    if client is None:
        logger.warning("weekly_outlook_no_ai")
        return None
    facts = _facts(snapshot, events)
    payload = await client.create_response(
        input_text=json.dumps(facts, default=str),
        instructions=INSTRUCTIONS,
        timeout_seconds=90.0,
        max_output_tokens=2500,
    )
    text = extract_output_text(payload).strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        data = json.loads(text)
    except ValueError:
        logger.warning("weekly_outlook_bad_json")
        return None
    if not _valid(data.get("en")):
        return None
    body = {
        "week": week.isoformat(),
        "generated_at": now.isoformat(),
        "price": (snapshot.get("quote") or {}).get("bid"),
        "en": data["en"],
        "rw": data["rw"] if _valid(data.get("rw")) else None,
    }
    return body


def save(body: dict[str, Any]) -> bool:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "INSERT INTO public.weekly_outlooks (week, body) VALUES ($1, $2::jsonb) "
            "ON CONFLICT (week) DO NOTHING RETURNING week",
            date.fromisoformat(body["week"]),
            json.dumps(body, default=str),
        )
        return bool(rows)
    if body["week"] in _MEM:
        return False
    _MEM[body["week"]] = body
    return True


def exists(week: date) -> bool:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return bool(fetch("SELECT 1 FROM public.weekly_outlooks WHERE week = $1", week))
    return week.isoformat() in _MEM


def latest(limit: int = 8) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT body FROM public.weekly_outlooks ORDER BY week DESC LIMIT $1", limit
        )
        return [
            r["body"] if isinstance(r["body"], dict) else json.loads(r["body"])
            for r in rows
        ]
    return [v for _k, v in sorted(_MEM.items(), reverse=True)][:limit]


def telegram_text(body: dict[str, Any]) -> str:
    en = body["en"]
    lines = [
        f"QuantForg weekly gold outlook · week of {body['week']}",
        "",
        en["summary"],
    ]
    if en.get("levels"):
        lines += ["", "Key levels:"] + [
            f"• {lv.get('label')}: {lv.get('price')}" for lv in en["levels"][:4]
        ]
    lines += ["", *[f"• {s}" for s in en.get("scenarios", [])[:2]]]
    if en.get("events"):
        lines += ["", "This week:"] + [f"• {e}" for e in en["events"][:5]]
    if en.get("risk"):
        lines += ["", str(en["risk"])]
    lines += [
        "",
        "Full outlook: https://www.quantforg.com/weekly-outlook",
        "Education only.",
    ]
    return "\n".join(lines)


def _recipients() -> list[int]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return [
            int(r["chat_id"])
            for r in fetch(
                "SELECT chat_id FROM public.customer_telegram_links "
                "WHERE alerts_enabled = TRUE"
            )
        ]
    from app.application.services import customer_telegram as ct

    return [int(v["chat_id"]) for v in ct._LINKS.values() if v.get("alerts_enabled")]


async def run_once(*, now: datetime | None = None) -> bool:
    """Monday from 05:00 UTC, once per week."""
    now = now or datetime.now(UTC)
    if now.weekday() != 0 or now.hour < 5:
        return False
    week = week_start(now)
    if await asyncio.to_thread(exists, week):
        return False
    body = await generate(now=now)
    if body is None or not await asyncio.to_thread(save, body):
        return False
    from app.application.services import customer_telegram as ct

    text = telegram_text(body)
    sent = 0
    for chat_id in await asyncio.to_thread(_recipients):
        if await asyncio.to_thread(ct.send_message, chat_id, text):
            sent += 1
    logger.info("weekly_outlook_published", week=body["week"], telegram=sent)
    return True


async def outlook_loop(interval_s: float = 900.0) -> None:
    while True:
        try:
            await run_once()
        except Exception:
            logger.exception("weekly_outlook_failed")
        await asyncio.sleep(interval_s)
