"""Trend signals for the Signals page (Twelve Data bars, no gateway)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.application.services import trend_signal_feed as tsf
from app.domain.institutional_trading.trend_following.engine import Bar

T0 = datetime(2026, 12, 1, tzinfo=UTC)


def _series(minutes: int, n: int = 300, *, breakout: bool = True) -> list[Bar]:
    bars = []
    price = 3000.0
    for i in range(n):
        o = price
        c = price + 0.5 + (0.6 if i % 2 else -0.6)
        bars.append(
            Bar(T0 + timedelta(minutes=minutes * i), o, max(o, c) + 1, min(o, c) - 1, c)
        )
        price = c
    if breakout:
        hi = max(b.high for b in bars[-22:-2])
        sig = bars[-2]
        bars[-2] = Bar(sig.open_time, sig.open, hi + 3, sig.low, hi + 2)
        nxt = bars[-1]
        bars[-1] = Bar(nxt.open_time, hi + 2, hi + 2.5, hi + 1.5, hi + 2.2)
    return bars


def _now_after(bars: list[Bar], minutes: int) -> datetime:
    return bars[-1].open_time + timedelta(minutes=minutes, seconds=1)


def test_m15_breakout_with_h1_uptrend_is_an_active_buy(monkeypatch):
    # Synthetic bars have no 2,400-bar H1 history for the M15 quality filter.
    monkeypatch.setenv("QF_TREND_M15_QUALITY", "off")
    m15 = _series(15)
    h1 = _series(60, breakout=False)
    h1 = [
        Bar(b.open_time - timedelta(hours=300), b.open, b.high, b.low, b.close)
        for b in h1
    ]
    now = _now_after(m15, 15)
    snap = tsf.latest_setup(m15, h1, now)
    setup = snap["setup"]
    assert setup is not None and setup["timeframe"] == "M15" and setup["side"] == 1
    assert setup["status"] == "ACTIVE"
    assert setup["stop_loss"] < setup["entry"] < setup["take_profit"]
    risk = setup["entry"] - setup["stop_loss"]
    assert abs((setup["take_profit"] - setup["entry"]) - 2 * risk) < 1e-6


def test_forming_bar_is_ignored():
    m15 = _series(15)
    now = m15[-1].open_time + timedelta(minutes=5)  # last bar still forming
    closed = tsf.closed_bars(m15, "M15", now)
    assert closed[-1].open_time == m15[-2].open_time


def test_wait_when_no_setup():
    flat = [
        Bar(T0 + timedelta(minutes=15 * i), 3000, 3001, 2999, 3000) for i in range(300)
    ]
    snap = tsf.latest_setup(flat, flat, _now_after(flat, 60))
    assert snap["setup"] is None
    assert "waits" in tsf._explain(snap) or "Waiting" in tsf._explain(snap)


def test_feed_fetches_once_per_closed_bar():
    calls: list[str] = []
    m15, h1 = _series(15), _series(60, breakout=False)

    def fetch(tf: str, _count: int) -> list[Bar]:
        calls.append(tf)
        return m15 if tf == "M15" else h1

    feed = tsf.TrendSignalFeed(fetch=fetch)
    now = datetime(2026, 12, 20, 10, 1, tzinfo=UTC)
    feed.snapshot(now)
    feed.snapshot(now + timedelta(minutes=5))
    assert calls == ["H1", "M15"]
    feed.snapshot(now + timedelta(minutes=15))
    assert calls == ["H1", "M15", "M15"]
    feed.snapshot(now + timedelta(minutes=60))
    assert calls.count("H1") == 2


def test_payload_shape(monkeypatch):
    monkeypatch.setenv("QF_TREND_M15_QUALITY", "off")
    m15 = _series(15)
    h1 = [
        Bar(b.open_time - timedelta(hours=300), b.open, b.high, b.low, b.close)
        for b in _series(60, breakout=False)
    ]
    feed = tsf.TrendSignalFeed(fetch=lambda tf, _c: m15 if tf == "M15" else h1)
    monkeypatch.setattr(tsf, "get_trend_signal_feed", lambda: feed)
    payload = tsf.signal_center_payload(_now_after(m15, 15))
    assert payload["source"] == "trend_strategy" and payload["fabricated"] is False
    item = payload["items"][0]
    assert item["symbol"] == "XAUUSD" and item["direction"] == "BUY"
    assert {"entry", "stop_loss", "take_profit", "rr"} <= set(item)
    assert payload["dashboard"]["buy_signals"] == 1


def test_fetch_error_is_reported_not_raised():
    def boom(_tf: str, _c: int) -> list[Bar]:
        raise RuntimeError("quota")

    feed = tsf.TrendSignalFeed(fetch=boom)
    snap = feed.snapshot(datetime(2026, 12, 20, tzinfo=UTC))
    assert snap["setup"] is None and "quota" in (snap["error"] or "")
