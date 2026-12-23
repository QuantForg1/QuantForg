import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.application.services import morning_brief as mb, price_alerts as pa
from app.application.services.trade_explainer import explain, explanations


@pytest.fixture(autouse=True)
def _reset():
    pa.reset_for_tests()
    mb._MEMORY.clear()
    yield
    pa.reset_for_tests()


def test_trade_explanation_uses_recorded_facts_only():
    t = SimpleNamespace(
        side="buy",
        timeframe="H1",
        regime="STRONG_UP",
        entry=Decimal("4312.40"),
        stop_loss=Decimal("4298.20"),
        take_profit=Decimal("4340.80"),
        planned_risk_usd=Decimal("14.20"),
        news_window="NEAR_NEWS",
        spread_at_entry=Decimal("0.31"),
        order_ticket=90011,
    )
    text = explain(t)
    assert "BUY on H1" in text and "strong uptrend" in text
    assert "stop 4298.20 (14.20 away" in text and "2R" in text
    assert "High-impact news" in text
    assert explanations([t]) == {"90011": text}
    assert explanations([SimpleNamespace(order_ticket=None)]) == {}


def test_price_alert_lifecycle_fires_once():
    a = pa.create("u1", direction="above", level=4300)
    pa.create("u1", direction="below", level=4100)
    assert pa.check(4250.0) == []
    fired = pa.check(4301.0)
    assert [x["id"] for x in fired] == [a["id"]]
    assert pa.check(4310.0) == []  # once
    assert len([x for x in pa.list_for("u1") if x["triggered_at"]]) == 1


def test_price_alert_validation_and_limit():
    with pytest.raises(ValueError):
        pa.create("u2", direction="sideways", level=4300)
    with pytest.raises(ValueError):
        pa.create("u2", direction="above", level=5)
    for i in range(pa.MAX_ACTIVE_PER_USER):
        pa.create("u2", direction="above", level=4300 + i)
    with pytest.raises(ValueError):
        pa.create("u2", direction="above", level=5000)


def test_morning_brief_generate_and_store(monkeypatch):
    async def fake_snapshot(**_kw):
        return {"generated_at_utc": "x", "quote": {"bid": 4300.0, "ask": 4300.4}}

    async def fake_chat(**_kw):
        return {"answer": "**Gold holds above 4,300.**"}

    from app.application.services import market_assistant as ma

    monkeypatch.setattr(mb, "_deps", lambda: (None, None))
    monkeypatch.setattr(ma, "cached_market_snapshot", fake_snapshot)
    monkeypatch.setattr(ma, "chat", fake_chat)
    now = datetime(2026, 12, 28, 6, 45, tzinfo=UTC)
    out = asyncio.run(mb.generate(now, client=object()))
    assert out["date"] == "2026-12-28"
    assert out["price_at"] == 4300.2
    assert mb.exists("2026-12-28")
