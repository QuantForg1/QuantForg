from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.institutional_trading.trend_following import engine as en

pytestmark = [pytest.mark.unit]


def _bars(closes: list[float], start: datetime, step: timedelta) -> list[en.Bar]:
    return [
        en.Bar(start + k * step, c, c + 0.5, c - 0.5, c) for k, c in enumerate(closes)
    ]


def test_channel_vote_needs_two_of_three() -> None:
    t0 = datetime(2026, 1, 5, tzinfo=UTC)
    flat = [100.0] * 60
    bars = _bars([*flat, 101.0], t0, timedelta(minutes=15))
    assert en.channel_vote(bars, len(bars) - 1, 1)
    assert not en.channel_vote(bars, len(bars) - 1, -1)
    # A 50-bar-old spike above blocks the 55-bar channel; 20 and 40 still vote.
    spiky = [100.0] * 60
    spiky[8] = 130.0
    bars = _bars([*spiky, 101.0], t0, timedelta(minutes=15))
    assert en.channel_vote(bars, len(bars) - 1, 1)
    # Spike inside 40 and 55 windows: only the 20-bar channel votes.
    spiky[30] = 130.0
    bars = _bars([*spiky, 101.0], t0, timedelta(minutes=15))
    assert not en.channel_vote(bars, len(bars) - 1, 1)


def test_h4_bars_only_completed_blocks() -> None:
    t0 = datetime(2026, 1, 5, 0, tzinfo=UTC)
    h1 = _bars([float(k) for k in range(10)], t0, timedelta(hours=1))  # 00:00..09:00
    h4 = en.h4_bars_from_h1(h1)
    assert [b.open_time.hour for b in h4] == [0, 4]  # 08:00 block not finished
    assert h4[0].open == 0.0 and h4[0].close == 3.0


def test_quality_fails_closed_without_history() -> None:
    t0 = datetime(2026, 1, 5, tzinfo=UTC)
    m15 = _bars([100.0] * 60 + [101.0], t0, timedelta(minutes=15))
    sig = en.TrendSignal("M15", 1, m15[-1].open_time, 2.0, 2.0, "UP", 1.0)
    ok, why = en.m15_quality_ok(sig, m15_bars=m15, h1_bars=[])
    assert not ok and why == "H4_HISTORY_SHORT"


def test_quality_passes_in_clean_uptrend() -> None:
    t0 = datetime(2025, 1, 1, tzinfo=UTC)
    h1 = _bars(
        [1000 + 0.1 * k for k in range(en.H1_BARS_FOR_H4)], t0, timedelta(hours=1)
    )
    m15 = _bars([100.0] * 60 + [101.0], t0, timedelta(minutes=15))
    up = en.TrendSignal("M15", 1, m15[-1].open_time, 2.0, 2.0, "UP", 1.0)
    down = en.TrendSignal("M15", -1, m15[-1].open_time, 2.0, 2.0, "DOWN", 1.0)
    assert en.m15_quality_ok(up, m15_bars=m15, h1_bars=h1) == (True, "")
    assert en.m15_quality_ok(down, m15_bars=m15, h1_bars=h1)[1] == "H4_TREND_DISAGREES"
