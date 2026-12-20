"""AI assistant: today's analyses are remembered and linked."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from app.application.services import (
    assistant_day_journal as adj,
    market_assistant as ma,
)


def test_bottom_line_strips_markdown():
    assert adj.bottom_line("\n**Gold holds above 4,310 support.**\n### Why") == (
        "Gold holds above 4,310 support."
    )
    assert adj.bottom_line("### Chart read\n- XAUUSD M15") == "Chart read"
    assert adj.bottom_line("") == ""


def test_journal_is_per_user_and_per_day():
    j = adj.AssistantDayJournal(memory_only=True)
    t = datetime(2026, 12, 20, 9, 30, tzinfo=UTC)
    j.record(
        "u1",
        question="Where is gold?",
        answer="**Bullish above 4310**",
        had_chart=False,
        price=4315.2,
        now=t,
    )
    j.record(
        "u2", question="x", answer="**Other user**", had_chart=False, price=None, now=t
    )
    today = j.today("u1", now=t + timedelta(hours=2))
    assert today == [
        {
            "time_utc": "09:30",
            "question": "Where is gold?",
            "bottom_line": "Bullish above 4310",
            "had_chart": False,
            "price": 4315.2,
        }
    ]
    assert j.today("u1", now=t + timedelta(days=1)) == []


def _collect(gen):
    async def run():
        return [x async for x in gen]

    return asyncio.run(run())


def test_stream_chat_links_and_records_today(monkeypatch):
    j = adj.AssistantDayJournal(memory_only=True)
    monkeypatch.setattr(adj, "get_assistant_day_journal", lambda: j)
    j.record(
        "u1",
        question="morning",
        answer="**Support 4300 holds**",
        had_chart=False,
        price=4305.0,
    )
    seen = {}

    async def fake_stream(client, **kw):
        live = kw["input_items"][-1]["content"][0]["text"]
        seen["live"] = json.loads(live.removeprefix("LIVE_DATA:\n"))
        yield {"type": "text", "text": "**Support broke, bias now neutral.**"}

    out = _collect(
        ma.stream_chat(
            client=SimpleNamespace(model="m"),
            history=[],
            message="Update?",
            images=[],
            snapshot={"quote": {"bid": 4290.0, "ask": 4290.4}},
            streamer=fake_stream,
            user_key="u1",
        )
    )
    assert seen["live"]["today_earlier_analyses"][0]["bottom_line"] == (
        "Support 4300 holds"
    )
    assert any("Linking 1 earlier" in o for o in out)
    entries = j.today("u1")
    assert entries[-1]["bottom_line"] == "Support broke, bias now neutral."
    assert entries[-1]["price"] == 4290.2


def test_instructions_cover_gold_only_and_screenshot_protocol():
    assert "GOLD ONLY" in ma.INSTRUCTIONS
    assert "### Chart read" in ma.INSTRUCTIONS
    assert "today_earlier_analyses" in ma.INSTRUCTIONS
    assert "quantforg_trend_strategy" in ma.INSTRUCTIONS
