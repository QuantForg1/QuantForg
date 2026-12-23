from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.application.services.market_assistant import daily_levels, sizing_guide


@dataclass
class C:
    open_time: datetime
    open: float
    high: float
    low: float
    close: float


def _bars(start, n, base=2000.0):
    return [
        C(
            start + timedelta(hours=i),
            base + i,
            base + i + 2,
            base + i - 2,
            base + i + 1,
        )
        for i in range(n)
    ]


def test_daily_levels_previous_day_and_pivots():
    now = datetime(2026, 12, 23, 9, 30, tzinfo=UTC)
    bars = _bars(datetime(2026, 12, 22, 0, tzinfo=UTC), 33)  # 22nd full + 23rd 00-08
    lv = daily_levels(bars, now)
    assert lv["available"]
    pd_ = lv["previous_day"]
    assert pd_["date"] == "2026-12-22"
    assert pd_["high"] == 2025.0 and pd_["low"] == 1998.0 and pd_["close"] == 2024.0
    p = (2025 + 1998 + 2024) / 3
    assert lv["pivots_classic"]["P"] == round(p, 2)
    assert lv["asia_range_00_07_utc"]["complete"] is True
    # the 09:00 bar is not closed at 09:30 -> today has 00..08 = 9 bars
    assert lv["today_so_far"]["closed_h1_bars"] == 9


def test_daily_levels_needs_previous_day():
    now = datetime(2026, 12, 23, 9, tzinfo=UTC)
    assert daily_levels(_bars(datetime(2026, 12, 23, 0, tzinfo=UTC), 5), now) == {
        "available": False
    }


def test_sizing_guide_math():
    tfs = [{"timeframe": "M15", "available": True, "atr14": 7.0}]
    g = sizing_guide(tfs, {"planned_risk_pct": "1.0"})
    row = next(r for r in g["stops"] if r["basis"].startswith("2.0"))
    assert row["risk_per_0_01_lot_usd"] == 14.0
    assert row["min_equity_for_0_01_lot_at_1pct"] == 1400.0
    assert g["user_risk_pct_per_trade"] == 1.0
