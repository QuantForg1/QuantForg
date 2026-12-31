"""M30, and signals a small account cannot afford."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.application.services import (
    customer_signal_fanout as fanout,
    trend_live_executor as tle,
)
from app.domain.institutional_trading.trend_following import engine as en
from tests.unit.test_trend_following_live import executor  # noqa: F401

pytestmark = [pytest.mark.unit]


def _only(monkeypatch: pytest.MonkeyPatch, stops: dict[str, float]) -> None:
    """Signals exist on these timeframes only, with these stop distances."""

    def latest(bars, *, timeframe):
        if timeframe not in stops:
            return None
        return en.TrendSignal(
            timeframe,
            1,
            bars[-1].open_time,
            stops[timeframe],
            2.0,
            "UP",
            stops[timeframe] / 2,
        )

    monkeypatch.setattr(tle, "latest_signal", latest)
    monkeypatch.setattr(tle, "confirmations_ok", lambda *_a, **_k: True)
    monkeypatch.setattr(tle, "h4_trend_ok", lambda *_a, **_k: (True, ""))
    monkeypatch.setattr(tle, "m15_quality_ok", lambda *_a, **_k: (True, ""))


def test_m30_trades_when_it_has_the_signal(executor, monkeypatch) -> None:  # noqa: F811
    ex, _adapter, port = executor
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "H1,M30,M15")
    _only(monkeypatch, {"M30": 8.0})
    diag = ex.run_once()
    assert diag["action"] == "submitted", diag
    assert diag["timeframe"] == "M30"
    assert port.calls[0]["intent"].comment.endswith("M30")


def test_unaffordable_signal_does_not_hide_a_smaller_one(
    executor,  # noqa: F811
    monkeypatch,
) -> None:
    ex, _adapter, port = executor  # $1,500 at 1% = $15 a trade
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "M30,M15")
    _only(monkeypatch, {"M30": 40.0, "M15": 9.0})
    diag = ex.run_once()
    assert diag["action"] == "submitted", diag
    assert diag["timeframe"] == "M15"
    assert diag["rejected_signals"][0]["reason"] == "MIN_LOT_ABOVE_RISK_BUDGET"
    assert len(port.calls) == 1


def test_signal_too_big_for_the_owner_still_reaches_customers(
    executor,  # noqa: F811
    monkeypatch,
) -> None:
    ex, _adapter, port = executor
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "M30,M15")
    _only(monkeypatch, {"M30": 40.0})
    sent: list[str] = []
    monkeypatch.setattr(
        fanout,
        "fan_out_signal",
        lambda **k: sent.append(k["timeframe"]) or {"queued": 1},
    )
    diag = ex.run_once()
    assert diag["reason"] == "MIN_LOT_ABOVE_RISK_BUDGET"
    assert port.calls == [] and sent == ["M30"]


def test_robot_never_sends_what_the_gateway_refuses(
    executor,  # noqa: F811
    monkeypatch,
) -> None:
    from app.domain.institutional_trading import runtime_policy as rp

    ex, adapter, port = executor
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "H1,M15")
    adapter.equity = Decimal("147")
    token = rp.use_runtime_policy(
        {
            "max_planned_risk_pct": "20",
            "max_aggregate_open_risk_pct": "30",
            "max_concurrent_positions": 2,
            "max_lot": "0.01",
            "max_spread": "0.80",
            "min_reward_risk": "1.50",
        }
    )
    try:
        # $25 fits the profile's 20% ($29.40) but not the gateway's 15% ($22.05).
        _only(monkeypatch, {"M15": 25.0})
        assert ex.run_once()["reason"] == "MIN_LOT_ABOVE_RISK_BUDGET"
        assert port.calls == []
        _only(monkeypatch, {"M15": 18.0})
        assert ex.run_once()["action"] == "submitted"
    finally:
        rp.reset_runtime_policy(token)


def test_gateway_caps_only_lower() -> None:
    assert tle.gateway_risk_caps_usd(Decimal(1000)) == (Decimal(150), Decimal(200))


def test_h4_filter_for_m30() -> None:
    t0 = datetime(2025, 1, 1, tzinfo=UTC)
    h1 = [
        en.Bar(t0 + timedelta(hours=k), c, c + 0.5, c - 0.5, c)
        for k, c in enumerate(1000 + 0.1 * n for n in range(en.H1_BARS_FOR_H4))
    ]
    up = en.TrendSignal("M30", 1, t0, 2.0, 2.0, "UP", 1.0)
    down = en.TrendSignal("M30", -1, t0, 2.0, 2.0, "DOWN", 1.0)
    assert en.h4_trend_ok(up, h1_bars=h1) == (True, "")
    assert en.h4_trend_ok(down, h1_bars=h1) == (False, "H4_TREND_DISAGREES")
    assert en.h4_trend_ok(up, h1_bars=h1[:50]) == (False, "H4_HISTORY_SHORT")
