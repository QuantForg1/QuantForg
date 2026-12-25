from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from typing import Any

import pytest

from app.application.services import weekly_outlook as wo

PART = {
    "summary": "Gold held above 4,000.",
    "levels": [{"label": "Support", "price": 3980}],
    "scenarios": [
        "If price holds above 4,000, watch 4,050.",
        "If it falls below 3,980, watch 3,940.",
    ],
    "events": ["Wed: US CPI"],
    "risk": "Use smaller size around CPI.",
}


class AI:
    async def create_response(self, **_kw: Any) -> dict[str, Any]:
        return {
            "output_text": "```json\n" + json.dumps({"en": PART, "rw": PART}) + "\n```"
        }


@pytest.fixture(autouse=True)
def _reset(monkeypatch: pytest.MonkeyPatch) -> None:
    wo.reset_for_tests()
    monkeypatch.setattr(
        "app.infrastructure.ai.openai_responses.extract_output_text",
        lambda p: p["output_text"],
    )
    monkeypatch.setattr(
        "app.application.services.news_alerts.upcoming_events", lambda **_k: []
    )


def test_generate_save_once_and_text() -> None:
    now = datetime(2026, 12, 28, 6, tzinfo=UTC)  # Monday
    body = asyncio.run(
        wo.generate(
            now=now, client=AI(), snapshot={"quote": {"bid": 4010}, "timeframes": []}
        )
    )
    assert body is not None and body["week"] == "2026-12-28" and body["rw"]["summary"]
    assert wo.save(body) and not wo.save(body)
    assert wo.latest()[0]["week"] == "2026-12-28"
    txt = wo.telegram_text(body)
    assert "Key levels" in txt and "Education only." in txt


def test_runs_only_monday_morning() -> None:
    assert asyncio.run(wo.run_once(now=datetime(2026, 12, 29, 6, tzinfo=UTC))) is False
    assert asyncio.run(wo.run_once(now=datetime(2026, 12, 28, 4, tzinfo=UTC))) is False
