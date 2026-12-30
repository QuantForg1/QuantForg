"""QuantForg 2.0 trend strategy: engine, sizing, health and live executor."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import trend_live_executor as tle
from app.application.services.trend_trade_store import (
    STATUS_CLOSED,
    STATUS_OPEN,
    TrendTradeStore,
)
from app.domain.institutional_trading import runtime_policy as rp
from app.domain.institutional_trading.trend_following.engine import (
    MIN_BARS,
    Bar,
    atr,
    ema,
    latest_signal,
    timeframe_for_equity,
)
from app.domain.institutional_trading.trend_following.health import strategy_health
from app.domain.institutional_trading.trend_following.sizing import size_lots
from app.domain.market_data.timeframe import Timeframe

T0 = datetime(2026, 12, 1, tzinfo=UTC)


def _trend_bars(n: int = 300, *, step: float = 0.5, breakout: bool = True) -> list[Bar]:
    """Rising market with noise, last bar closes above the prior 20-bar high."""
    bars = []
    price = 3000.0
    for i in range(n):
        wiggle = 3.0 if i % 2 else -3.0
        o = price
        c = price + step + wiggle * 0.2
        bars.append(
            Bar(T0 + timedelta(minutes=15 * i), o, max(o, c) + 2, min(o, c) - 2, c)
        )
        price = c
    if breakout:
        last = bars[-1]
        hi = max(b.high for b in bars[-21:-1])
        bars[-1] = Bar(last.open_time, last.open, hi + 6, last.low, hi + 5)
    else:
        last = bars[-1]
        bars[-1] = Bar(
            last.open_time, last.open, last.open + 0.1, last.open - 30, last.open - 29
        )
    return bars


# -- engine ---------------------------------------------------------------


def test_ema_seeds_with_first_value():
    assert ema([10, 10, 10], 5) == [10.0, 10.0, 10.0]
    out = ema([0, 10], 3)
    assert out[1] == pytest.approx(5.0)


def test_atr_first_value_is_range():
    bars = [Bar(T0, 1, 3, 1, 2), Bar(T0, 2, 2.5, 1.5, 2)]
    assert atr(bars)[0] == 2


def test_long_signal_on_breakout_in_uptrend():
    sig = latest_signal(_trend_bars(), timeframe="M15")
    assert sig is not None and sig.side == 1 and sig.regime == "UP"
    assert sig.stop_distance > 0 and sig.target_r == 2.0


def test_no_signal_without_breakout_or_history():
    assert latest_signal(_trend_bars(breakout=False), timeframe="M15") is None
    assert latest_signal(_trend_bars()[-(MIN_BARS - 1) :], timeframe="M15") is None


def test_timeframe_follows_affordability():
    assert timeframe_for_equity(1000, h1_min_lot_loss=35, risk_pct=1) == "M15"
    assert timeframe_for_equity(4000, h1_min_lot_loss=35, risk_pct=1) == "H1"


# -- sizing ---------------------------------------------------------------


def _size(budget, stop, *, commission="0", max_lot="0.03"):
    return size_lots(
        budget_usd=Decimal(budget),
        stop_distance=Decimal(stop),
        spread=Decimal("0.4"),
        slippage=Decimal("0.1"),
        money_per_unit_per_lot=Decimal("100"),
        commission_per_order=Decimal(commission),
        min_lot=Decimal("0.01"),
        lot_step=Decimal("0.01"),
        max_lot=Decimal(max_lot),
    )


def test_min_lot_above_budget_is_a_skip_not_a_forced_trade():
    plan = _size("10", "17")
    assert not plan.ok and plan.reason == "MIN_LOT_ABOVE_RISK_BUDGET"
    assert plan.planned_risk_usd == Decimal("17.50")


def test_fits_one_min_lot_and_never_exceeds_budget():
    plan = _size("10", "8")
    assert plan.ok and plan.lots == Decimal("0.01")
    assert plan.planned_risk_usd <= Decimal("10")


def test_max_lot_caps_large_accounts():
    plan = _size("500", "5")
    assert plan.lots == Decimal("0.03")


def test_commission_reduces_the_lot():
    assert _size("20", "8").lots == Decimal("0.02")
    assert _size("20", "8", commission="5").lots == Decimal("0.01")


# -- health ---------------------------------------------------------------


def test_health_statuses():
    assert strategy_health([1.0] * 5)["status"] == "INSUFFICIENT_DATA"
    assert strategy_health([2.0, -1.0] * 15)["status"] == "ACTIVE"
    assert strategy_health([1.0, -1.0] * 15)["status"] == "WATCH"
    assert strategy_health([0.5, -1.0] * 15)["status"] == "PAUSE"
    assert strategy_health([-1.0] * 20 + [5.0] * 10)["status"] == "PAUSE"


# -- executor -------------------------------------------------------------


@dataclass
class _Rate:
    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal


@dataclass
class _Adapter:
    bars: list[Bar]
    equity: Decimal = Decimal("1000")
    positions: list[Any] = field(default_factory=list)
    deals: list[Any] = field(default_factory=list)

    def account_info(self):
        return SimpleNamespace(equity=self.equity, balance=self.equity)

    def list_positions(self):
        return list(self.positions)

    def latest_tick(self, _symbol):
        last = self.bars[-1].close
        return SimpleNamespace(
            bid=Decimal(str(last)), ask=Decimal(str(last)) + Decimal("0.4")
        )

    def symbol_info(self, _symbol):
        return SimpleNamespace(
            contract_size=Decimal("100"),
            tick_size=Decimal("0.01"),
            tick_value=Decimal("1"),
            volume_min=Decimal("0.01"),
            volume_step=Decimal("0.01"),
            volume_max=Decimal("100"),
            digits=2,
        )

    def copy_rates_from_pos(self, _symbol, timeframe, _pos, count):
        rows = [
            _Rate(
                b.open_time,
                Decimal(str(b.open)),
                Decimal(str(b.high)),
                Decimal(str(b.low)),
                Decimal(str(b.close)),
            )
            for b in self.bars
        ]
        forming = _Rate(
            self.bars[-1].open_time + timedelta(minutes=15),
            rows[-1].close,
            rows[-1].close,
            rows[-1].close,
            rows[-1].close,
        )
        return [*rows, forming][-count:]

    def history_deals(self, *, date_from=None, date_to=None):
        return list(self.deals)


class _Port:
    def __init__(self, outcome="success"):
        self.calls: list[dict[str, Any]] = []
        self.outcome = outcome

    def submit_market(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(outcome=self.outcome, order_ticket=555, message="ok")


class _Manage:
    def __init__(self):
        self.calls: list[dict[str, Any]] = []

    def modify_sltp(self, **kwargs):
        self.calls.append({"method": "modify_sltp", **kwargs})
        return SimpleNamespace(outcome="success")

    def close_position(self, **kwargs):
        self.calls.append({"method": "close_position", **kwargs})
        return SimpleNamespace(outcome="success")


@pytest.fixture
def executor(monkeypatch):
    rp.set_risk_scale(Decimal("1"))
    token = rp.use_runtime_policy(
        {
            "max_planned_risk_pct": "1.0",
            "max_aggregate_open_risk_pct": "2.0",
            "max_concurrent_positions": 2,
            "max_lot": "0.03",
            "max_spread": "0.80",
            "min_reward_risk": "1.50",
        }
    )
    monkeypatch.setattr(
        "app.application.services.runtime_policy_store.install_cycle_policy",
        lambda _uid: SimpleNamespace(ok=True, version=7),
    )
    monkeypatch.setattr(
        "app.application.services.equity_peak_store.observe_equity_peak",
        lambda eq: (eq, True),
    )
    monkeypatch.setattr(
        "app.domain.institutional_trading.owner_live_limits.resolve_entry_commission",
        lambda _s, _v: Decimal("0"),
    )
    # $1,500 so one 0.01 lot (~$10.5 at this ATR) fits the 1% budget on M15.
    bars = _trend_bars(step=0.3)
    adapter = _Adapter(bars=bars, equity=Decimal("1500"))
    port = _Port()
    runtime = SimpleNamespace(
        mt5_adapter=adapter,
        guarded_submit=port,
        guarded_manage=_Manage(),
        user_id=uuid4(),
    )
    ex = tle.TrendLiveExecutor(runtime, store=TrendTradeStore(memory_only=True))
    ex._symbol = "XAUUSD"
    monkeypatch.setattr(ex, "_identity", lambda: (runtime.user_id, 123))
    yield ex, adapter, port
    rp.reset_runtime_policy(token)
    rp.set_risk_scale(Decimal("1"))


def test_executor_submits_once_per_signal(executor):
    ex, _adapter, port = executor
    diag = ex.run_once()
    assert diag["action"] == "submitted", diag
    assert diag["timeframe"] in {"M15", "H1"}
    assert len(port.calls) == 1
    intent = port.calls[0]["intent"]
    assert intent.side.value == "buy"
    assert intent.stop_loss is not None and intent.take_profit is not None
    assert intent.comment.startswith("QF-TREND")
    assert Decimal(diag["order"]["planned_risk_usd"]) <= Decimal("15")
    again = ex.run_once()
    assert again["reason"] == "SIGNAL_ALREADY_HANDLED"
    assert len(port.calls) == 1


def test_executor_respects_max_positions(executor):
    ex, adapter, port = executor
    pos = SimpleNamespace(
        ticket=1,
        symbol="XAUUSD",
        side="buy",
        volume=Decimal("0.01"),
        open_price=Decimal("3100"),
        stop_loss=Decimal("3090"),
        magic=260720,
        comment="QF-TREND M15",
    )
    adapter.positions = [pos, SimpleNamespace(**{**pos.__dict__, "ticket": 2})]
    diag = ex.run_once()
    assert diag["reason"].startswith("MAX_POSITIONS") or port.calls == []
    assert port.calls == []


def test_executor_blocks_on_wide_spread(executor, monkeypatch):
    ex, adapter, port = executor
    monkeypatch.setattr(
        adapter,
        "latest_tick",
        lambda _s: SimpleNamespace(bid=Decimal("3000"), ask=Decimal("3001.5")),
    )
    assert ex.run_once()["reason"] == "SPREAD_ABOVE_MAX"
    assert port.calls == []


def test_executor_health_pause_stops_entries(executor):
    ex, _adapter, port = executor
    for i in range(30):
        key = f"k{i}"
        from app.application.services.trend_trade_store import TrendTrade

        ex.store.claim(TrendTrade(key, "M15", "buy", T0, key))
        ex.store.update(
            key,
            status=STATUS_CLOSED,
            r_multiple=Decimal("-1"),
            closed_at=datetime.now(UTC) - timedelta(hours=30 - i),
        )
    assert ex.run_once()["reason"] == "STRATEGY_HEALTH_PAUSE"
    assert port.calls == []


def test_health_probation_after_cooldown_halves_risk():
    from app.domain.institutional_trading.trend_following.health import (
        health_lifecycle,
    )

    now = datetime.now(UTC)
    old = [(now - timedelta(days=10, hours=i), -1.0) for i in range(30)][::-1]
    life = health_lifecycle(old, now=now)
    assert life["status"] == "PROBATION"
    assert life["entries_allowed"] is True
    assert life["risk_scale"] == 0.5
    recent = [(now - timedelta(hours=30 - i), -1.0) for i in range(30)]
    life = health_lifecycle(recent, now=now)
    assert life["status"] == "PAUSE" and life["entries_allowed"] is False
    few = [(now, -1.0)] * 5
    assert health_lifecycle(few, now=now)["status"] == "INSUFFICIENT_DATA"


def test_health_report_segments():
    from app.domain.institutional_trading.trend_following.health import health_report

    now = datetime.now(UTC)
    rows = [
        {
            "closed_at": now - timedelta(hours=100 - i),
            "opened_at": (now - timedelta(hours=101 - i)),
            "r_multiple": 2.0 if i % 3 == 0 else -1.0,
            "timeframe": "H1" if i % 2 else "M15",
            "regime": "STRONG_UP",
            "spread_at_entry": 0.3,
            "slippage": 0.05,
        }
        for i in range(60)
    ]
    rep = health_report(rows, now=now)
    assert set(rep["by_timeframe"]) == {"H1", "M15"}
    assert rep["by_regime"]["STRONG_UP"]["trades"] == 60
    assert rep["all_time"]["expectancy_ci95"][0] is not None
    assert rep["execution"]["measured_trades"] == 60
    assert rep["lifecycle"]["status"] in {"ACTIVE", "WATCH", "PAUSE", "PROBATION"}


def test_rejected_submit_is_journaled(executor):
    ex, _adapter, port = executor
    port.outcome = "rejected"
    assert ex.run_once()["action"] == "rejected"
    assert ex.store.recent(1)[0].status == "REJECTED"


def test_reconcile_closes_trade_with_r_multiple(executor):
    ex, adapter, _port = executor
    assert ex.run_once()["action"] == "submitted"
    row = ex.store.open_trades()[0]
    assert row.status == STATUS_OPEN and row.order_ticket == 555
    adapter.deals = [
        SimpleNamespace(
            position_id=555,
            order_ticket=555,
            deal_type="entry_in",
            profit=Decimal("0"),
            commission=Decimal("0"),
            swap=Decimal("0"),
            time=T0,
        ),
        SimpleNamespace(
            position_id=555,
            order_ticket=556,
            deal_type="entry_out",
            profit=row.planned_risk_usd * 2,
            commission=Decimal("0"),
            swap=Decimal("0"),
            time=T0 + timedelta(hours=3),
        ),
    ]
    closed = ex.reconcile([])
    assert len(closed) == 1
    assert ex.store.closed_r_multiples() == [2.0]


def test_trend_mode_flag(monkeypatch):
    monkeypatch.setenv("QF_LIVE_STRATEGY", "trend")
    assert tle.trend_live_enabled()
    monkeypatch.setenv("QF_LIVE_STRATEGY", "")
    assert not tle.trend_live_enabled()


def test_closed_drops_forming_bar():
    rows = [SimpleNamespace(open_time=T0 + timedelta(minutes=i)) for i in range(3)]
    assert [r.open_time for r in tle._closed(rows)] == [T0, T0 + timedelta(minutes=1)]
    assert Timeframe.M15.duration == timedelta(minutes=15)


def _open_trade(ex, *, tf, opened_at, entry="3000", sl="2990", tp="3020"):
    from app.application.services.trend_trade_store import TrendTrade

    key = f"{tf}|x|buy"
    ex.store.claim(
        TrendTrade(
            key,
            tf,
            "buy",
            T0,
            key,
            entry=Decimal(entry),
            stop_loss=Decimal(sl),
            take_profit=Decimal(tp),
            planned_risk_usd=Decimal("10"),
            opened_at=opened_at,
        )
    )
    ex.store.update(key, status=STATUS_OPEN, order_ticket=777)
    return SimpleNamespace(
        ticket=777,
        side="buy",
        open_price=Decimal(entry),
        stop_loss=Decimal(sl),
        take_profit=Decimal(tp),
        volume=Decimal("0.01"),
    )


def _manage(ex, pos, bid, now):
    return ex.manage(
        [pos],
        symbol="XAUUSD",
        bid=Decimal(bid),
        ask=Decimal(bid) + Decimal("0.4"),
        digits=2,
        user_id=uuid4(),
        login=1,
        now=now,
    )


def test_h1_breakeven_moves_stop_once_at_one_r(executor):
    ex, _a, _p = executor
    port = ex.runtime.guarded_manage
    pos = _open_trade(ex, tf="H1", opened_at=T0)
    assert _manage(ex, pos, "3009", T0 + timedelta(hours=1)) == []
    acts = _manage(ex, pos, "3010.5", T0 + timedelta(hours=1))
    assert acts and acts[0]["action"] == "breakeven"
    call = port.calls[-1]
    assert call["stop_loss"] == Decimal("3000.45")
    assert call["take_profit"] == Decimal("3020")
    moved = SimpleNamespace(**{**pos.__dict__, "stop_loss": Decimal("3000.45")})
    assert _manage(ex, moved, "3011", T0 + timedelta(hours=2)) == []


def test_m15_breakeven_off_keeps_stop_and_uses_24h_time_stop(executor, monkeypatch):
    monkeypatch.setenv("QF_TREND_BREAKEVEN_R", "off")
    ex, _a, _p = executor
    port = ex.runtime.guarded_manage
    pos = _open_trade(ex, tf="M15", opened_at=T0)
    assert _manage(ex, pos, "3015", T0 + timedelta(hours=2)) == []
    acts = _manage(ex, pos, "3001", T0 + timedelta(hours=24))
    assert acts[0]["action"] == "time_stop"
    assert port.calls[-1]["method"] == "close_position"
    assert port.calls[-1]["side"] == "sell"


def test_high_impact_news_blocks_new_entries(executor):
    from app.domain.institutional_trading.news_protection import NewsEvent

    ex, _a, port = executor

    class _Cal:
        def events_near(self, *, as_of, minutes_before, minutes_after):
            return [NewsEvent("NFP", "Non-Farm Payrolls", as_of, "high")]

    ex.news_calendar = _Cal()
    diag = ex.run_once()
    assert diag["reason"] == "HIGH_IMPACT_NEWS"
    assert port.calls == []


def test_h1_requires_trend_strength():
    from app.domain.institutional_trading.trend_following import engine as eng

    bars = _trend_bars()
    assert latest_signal(bars, timeframe="M15") is not None
    closes = [b.close for b in bars]
    gap = abs(ema(closes, 50)[-1] - ema(closes, 200)[-1])
    a = atr(bars)[-1]
    expected = gap >= eng.MIN_TREND_SEPARATION_ATR["H1"] * a
    assert (latest_signal(bars, timeframe="H1") is not None) == expected


def test_cycle_error_classification():
    assert (
        tle.classify_cycle_error(
            RuntimeError("CLOUDFLARE_ORIGIN_UNREACHABLE: Gateway /health failed")
        )
        == "GATEWAY_UNREACHABLE"
    )
    assert tle.classify_cycle_error(RuntimeError("gold symbol not found")) == (
        "SYMBOL_UNAVAILABLE"
    )
    assert tle.classify_cycle_error(ValueError("x")) == "CYCLE_ERROR:ValueError"


def test_m15_needs_h1_agreement():
    from app.domain.institutional_trading.trend_following.engine import (
        higher_timeframe_agrees,
    )

    sig = latest_signal(_trend_bars(), timeframe="M15")
    assert sig is not None and sig.side == 1
    up = _trend_bars(breakout=False)
    down = [
        Bar(b.open_time, -b.open + 7000, -b.low + 7000, -b.high + 7000, -b.close + 7000)
        for b in up
    ]
    assert higher_timeframe_agrees(sig, up)
    assert not higher_timeframe_agrees(sig, down)
    assert not higher_timeframe_agrees(sig, up[:50])


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", set(range(24))),
        ("7-12", {7, 8, 9, 10, 11}),
        ("0-2,17-19", {0, 1, 17, 18}),
        ("22-2", {22, 23, 0, 1}),
        ("5", {5}),
        ("bad", set(range(24))),
        ("25", set(range(24))),
    ],
)
def test_trading_hours_parsing(monkeypatch, raw, expected):
    monkeypatch.setenv("QF_TREND_TRADING_HOURS_UTC", raw)
    assert tle.allowed_trading_hours_utc() == expected


def test_outside_trading_hours_blocks_entries_only(executor, monkeypatch):
    ex, _a, port = executor
    now_h = datetime.now(UTC).hour
    other = (now_h + 3) % 24
    monkeypatch.setenv("QF_TREND_TRADING_HOURS_UTC", str(other))
    assert ex.run_once()["reason"] == "OUTSIDE_TRADING_HOURS"
    assert port.calls == []


def test_extra_timeframes_and_trail_settings(monkeypatch):
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "m5, h1,XX")
    assert tle.extra_timeframes() == {"M5", "H1"}
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "")
    assert tle.extra_timeframes() == set()
    monkeypatch.setenv("QF_TREND_TRAIL_ATR", "3")
    assert tle.trail_atr_multiple() == Decimal("3")
    for bad in ("", "0.1", "abc", "50"):
        monkeypatch.setenv("QF_TREND_TRAIL_ATR", bad)
        assert tle.trail_atr_multiple() is None


def test_m5_needs_strong_h1_and_m15_agreement():
    from app.domain.institutional_trading.trend_following.engine import (
        TrendSignal,
        confirmations_ok,
    )

    up = _trend_bars(breakout=False)
    down = [
        Bar(b.open_time, -b.open + 7000, -b.low + 7000, -b.high + 7000, -b.close + 7000)
        for b in up
    ]
    sig = TrendSignal("M5", 1, T0, 2.0, 2.0, "UP", 1.0)
    from app.domain.institutional_trading.trend_following.engine import strong_trend

    strong = strong_trend(up)
    assert confirmations_ok(sig, h1_bars=up, m15_bars=up) is strong
    assert not confirmations_ok(sig, h1_bars=up, m15_bars=down)
    assert not confirmations_ok(sig, h1_bars=down, m15_bars=up)


def test_h1_trail_moves_stop_beyond_breakeven(executor, monkeypatch):
    ex, _a, _p = executor
    monkeypatch.setenv("QF_TREND_TRAIL_ATR", "1")
    monkeypatch.setattr(ex, "_h1_atr", lambda _s: Decimal("2"))
    port = ex.runtime.guarded_manage
    pos = _open_trade(ex, tf="H1", opened_at=T0)
    acts = _manage(ex, pos, "3015", T0 + timedelta(hours=1))
    assert acts and acts[0]["action"] == "breakeven"
    assert port.calls[-1]["stop_loss"] == Decimal("3013.00")


def test_h1_trades_small_account_with_adaptive_stop(executor, monkeypatch):
    ex, adapter, _port = executor
    adapter.equity = Decimal("1000")
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "H1,M15")
    diag = ex.run_once()
    assert diag["action"] == "submitted", diag
    assert diag["timeframe"] == "H1"
    mult = Decimal(diag["h1_stop_atr"])
    assert mult < Decimal("2.0")
    assert Decimal(diag["order"]["planned_risk_usd"]) <= Decimal("10")


def test_h1_skipped_when_even_one_atr_does_not_fit(executor, monkeypatch):
    ex, adapter, _port = executor
    adapter.equity = Decimal("300")
    monkeypatch.setenv("QF_TREND_EXTRA_TIMEFRAMES", "H1")
    diag = ex.run_once()
    assert diag["h1_stop_atr"] is None
    assert "H1" not in diag["timeframes"]


def test_loss_streak_cooldown_rules():
    from app.domain.institutional_trading.trend_following.health import (
        loss_streak_cooldown_until,
    )

    t = [T0 + timedelta(hours=i) for i in range(10)]
    assert loss_streak_cooldown_until([(t[0], -1), (t[1], -1)]) is None
    until = loss_streak_cooldown_until([(t[0], -1), (t[1], -1), (t[2], -1)])
    assert until == t[2] + timedelta(hours=12)
    # a win resets the run
    assert (
        loss_streak_cooldown_until([(t[0], -1), (t[1], 2), (t[2], -1), (t[3], -1)])
        is None
    )
    # after a pause the count restarts: one more loss does not re-trigger
    hist = [(t[0], -1), (t[1], -1), (t[2], -1), (t[2] + timedelta(hours=13), -1)]
    assert loss_streak_cooldown_until(hist) == t[2] + timedelta(hours=12)


def test_equity_curve_scale():
    from app.domain.institutional_trading.trend_following.health import (
        equity_curve_scale,
    )

    assert equity_curve_scale([1.0] * 10) == 1.0
    assert equity_curve_scale([1.0] * 40) == 1.0
    assert equity_curve_scale([1.0] * 30 + [-1.0] * 10) == 0.5


def test_executor_pauses_after_three_losses(executor):
    from app.application.services.trend_trade_store import TrendTrade

    ex, _a, port = executor
    now = datetime.now(UTC)
    for i in range(3):
        key = f"loss{i}"
        ex.store.claim(TrendTrade(key, "M15", "buy", T0, key))
        ex.store.update(
            key,
            status=STATUS_CLOSED,
            r_multiple=Decimal("-1"),
            closed_at=now - timedelta(hours=3 - i),
        )
    diag = ex.run_once()
    assert diag["reason"] == "LOSS_STREAK_COOLDOWN"
    assert port.calls == []


def test_losing_streak_count():
    t = [T0 + timedelta(hours=i) for i in range(5)]
    assert tle.losing_streak([]) == 0
    assert tle.losing_streak([(t[0], -1), (t[1], 2), (t[2], -1), (t[3], -0.5)]) == 2


def _close_losses(ex, n, *, start):
    from app.application.services.trend_trade_store import TrendTrade

    for i in range(n):
        key = f"l{i}"
        ex.store.claim(TrendTrade(key, "M15", "buy", T0, key))
        ex.store.update(
            key,
            status=STATUS_CLOSED,
            r_multiple=Decimal("-1"),
            closed_at=start + timedelta(minutes=i),
        )


def test_reduce_after_losses_halves_risk(executor, monkeypatch):
    ex, adapter, _port = executor
    adapter.equity = Decimal("3000")
    monkeypatch.setenv("QF_TREND_REDUCE_AFTER_LOSSES", "2")
    monkeypatch.setenv("QF_TREND_LOSS_PAUSE", "off")
    _close_losses(ex, 2, start=datetime.now(UTC) - timedelta(days=2))
    diag = ex.run_once()
    assert diag["loss_streak_scale"] == "0.5"
    assert diag["action"] == "submitted", diag
    assert Decimal(diag["risk_budget_usd"]) <= Decimal("15")


def test_min_lot_floor_off_by_default_rejects(executor, monkeypatch):
    ex, _adapter, _port = executor
    monkeypatch.setenv("QF_TREND_REDUCE_AFTER_LOSSES", "2")
    # The fake adapter has no 2,400-bar H1 history for the M15 quality filter.
    monkeypatch.setenv("QF_TREND_M15_QUALITY", "off")
    monkeypatch.setenv("QF_TREND_LOSS_PAUSE", "off")
    _close_losses(ex, 2, start=datetime.now(UTC) - timedelta(days=2))
    diag = ex.run_once()
    assert diag.get("action") != "submitted", diag
    assert diag["reason"] == "MIN_LOT_ABOVE_RISK_BUDGET"
    assert not diag.get("min_lot_floor")


def test_min_lot_floor_keeps_small_account_trading(executor, monkeypatch):
    ex, _adapter, _port = executor
    monkeypatch.setenv("QF_TREND_MIN_LOT_FLOOR", "on")
    # 1,500 x 1% = $15 fits one 0.01 lot (~$10.5); halved ($7.5) does not.
    monkeypatch.setenv("QF_TREND_REDUCE_AFTER_LOSSES", "2")
    # The fake adapter has no 2,400-bar H1 history for the M15 quality filter.
    monkeypatch.setenv("QF_TREND_M15_QUALITY", "off")
    monkeypatch.setenv("QF_TREND_LOSS_PAUSE", "off")
    _close_losses(ex, 2, start=datetime.now(UTC) - timedelta(days=2))
    diag = ex.run_once()
    assert diag["action"] == "submitted", diag
    assert diag.get("min_lot_floor") is True
    assert diag["order"]["volume"] == "0.01"
    assert Decimal(diag["order"]["planned_risk_usd"]) <= Decimal("15")


def test_unknown_equity_peak_blocks_new_entries(executor, monkeypatch):
    ex, _adapter, port = executor
    monkeypatch.setattr(
        "app.application.services.equity_peak_store.observe_equity_peak",
        lambda _eq: (None, False),
    )
    diag = ex.run_once()
    assert diag["reason"] == "EQUITY_PEAK_UNAVAILABLE"
    assert port.calls == []


def test_admin_suspend_stops_new_entries(executor, monkeypatch):
    ex, _adapter, port = executor
    monkeypatch.setenv("QF_TREND_ENTRIES_SUSPENDED", "on")
    assert ex.run_once()["reason"] == "STRATEGY_SUSPENDED_BY_ADMIN"
    assert port.calls == []


def test_report_has_risk_snapshot(executor):
    ex, _adapter, _port = executor
    risk = ex.report()["risk"]
    assert risk["risk_per_trade_pct"] == "1.0"
    assert risk["min_lot_floor"] == "off"
    assert "explanations" in risk


def _rows(n, *, hour, r, regime="STRONG_UP", spread=0.3):
    base = datetime(2026, 12, 1, tzinfo=UTC)
    return [
        {
            "opened_at": base.replace(hour=hour) + timedelta(days=i % 20, minutes=i),
            "closed_at": base + timedelta(days=i % 20, hours=5),
            "r_multiple": r(i),
            "regime": regime,
            "spread_at_entry": Decimal(str(spread)),
        }
        for i in range(n)
    ]


def test_normal_entry_spread_needs_20_samples():
    assert tle.normal_entry_spread(_rows(10, hour=8, r=lambda _i: 1.0)) is None
    assert tle.normal_entry_spread(_rows(25, hour=8, r=lambda _i: 1.0)) == Decimal(
        "0.3"
    )


def test_underperforming_session_detected_only_with_evidence():
    losing = _rows(40, hour=13, r=lambda i: -1.0 if i % 5 else 0.5)
    assert tle.underperforming_segment(losing, hour=14, h1_strong=None) == (
        "session:NEW_YORK"
    )
    assert tle.underperforming_segment(losing, hour=8, h1_strong=None) is None
    few = _rows(12, hour=13, r=lambda _i: -1.0)
    assert tle.underperforming_segment(few, hour=14, h1_strong=None) is None
    winning = _rows(40, hour=13, r=lambda i: 2.0 if i % 2 else -1.0)
    assert tle.underperforming_segment(winning, hour=14, h1_strong=None) is None


def test_underperforming_regime_strength():
    weak = _rows(35, hour=8, r=lambda i: -1.0 if i % 6 else 0.5, regime="WEAK_UP")
    assert tle.underperforming_segment(weak, hour=-1, h1_strong=False) == (
        "regime:WEAK"
    )
    assert tle.underperforming_segment(weak, hour=-1, h1_strong=True) is None


def test_m15_breakeven_and_profit_lock_by_default(executor, monkeypatch):
    monkeypatch.delenv("QF_TREND_BREAKEVEN_R", raising=False)
    monkeypatch.delenv("QF_TREND_LOCK_AT_R", raising=False)
    ex, _a, _p = executor
    port = ex.runtime.guarded_manage
    pos = _open_trade(ex, tf="M15", opened_at=T0)
    acts = _manage(ex, pos, "3011", T0 + timedelta(hours=1))
    assert acts[0]["action"] == "breakeven"
    assert port.calls[-1]["stop_loss"] == Decimal("3000.45")
    moved = SimpleNamespace(**{**pos.__dict__, "stop_loss": Decimal("3000.45")})
    acts = _manage(ex, moved, "3015.5", T0 + timedelta(hours=2))
    assert port.calls[-1]["stop_loss"] == Decimal("3005.00")


def test_target_touch_closes_sell_missed_by_spread(executor, monkeypatch):
    monkeypatch.delenv("QF_TREND_TARGET_TOUCH_CLOSE", raising=False)
    from app.application.services.trend_trade_store import TrendTrade

    ex, _a, _p = executor
    port = ex.runtime.guarded_manage
    key = "M5|x|sell"
    ex.store.claim(
        TrendTrade(
            key,
            "M5",
            "sell",
            T0,
            key,
            entry=Decimal("3532"),
            stop_loss=Decimal("3541.66"),
            take_profit=Decimal("3513.71"),
            planned_risk_usd=Decimal("10"),
            opened_at=T0,
        )
    )
    ex.store.update(key, status=STATUS_OPEN, order_ticket=888)
    pos = SimpleNamespace(
        ticket=888,
        side="sell",
        open_price=Decimal("3532"),
        stop_loss=Decimal("3541.66"),
        take_profit=Decimal("3513.71"),
        volume=Decimal("0.01"),
    )
    acts = _manage(ex, pos, "3513.70", T0 + timedelta(hours=1))
    assert acts[0]["action"] == "target_close"
    assert (
        port.calls[-1]["method"] == "close_position" and port.calls[-1]["side"] == "buy"
    )
