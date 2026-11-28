from __future__ import annotations

from datetime import UTC, datetime

from app.application.services.robot_health import classify

WED = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)
SAT = datetime(2026, 11, 28, 10, 0, tzinfo=UTC)


def test_weekend_is_market_closed_regardless_of_state() -> None:
    assert classify("ENABLED", now=SAT, last_trade=None)[0] == "market_closed"


def test_enabled_weekday_is_active_and_paused_is_paused() -> None:
    assert classify("ENABLED", now=WED, last_trade=None)[0] == "active"
    assert classify("PAUSED", now=WED, last_trade=None)[0] == "paused"
