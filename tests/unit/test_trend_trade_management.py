"""Trade management: breakeven, trailing, broker confirmation, recovery."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from itertools import pairwise
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import (
    trend_live_executor as tle,
    trend_position_state as tps,
)
from app.application.services.trend_trade_store import (
    STATUS_OPEN,
    STATUS_REJECTED,
    TrendTrade,
    TrendTradeStore,
)
from app.domain.institutional_trading.operations.quantforg_position_cap import (
    QUANTFORG_MAGIC,
)
from app.domain.institutional_trading.trend_following import exits
from app.domain.institutional_trading.trend_following.engine import Bar

pytestmark = [pytest.mark.unit, pytest.mark.trading_core]
T0 = datetime(2026, 12, 31, 8, 0, tzinfo=UTC)


class _Broker:
    """Holds one position; ``mode`` decides how it answers a request."""

    def __init__(self, side: str, *, tp_r: int = 2) -> None:
        self.sign = 1 if side == "buy" else -1
        self.mode = "accept"
        self.calls: list[dict[str, Any]] = []
        self.pos = SimpleNamespace(
            ticket=9,
            side=side,
            symbol="GOLD",
            volume=D("0.01"),
            open_price=D("3500"),
            stop_loss=D("3500") - self.sign * 10,
            take_profit=D("3500") + self.sign * 10 * tp_r,
            swap=D("0"),
            profit=D("0"),
            magic=QUANTFORG_MAGIC,
            comment="QF-TREND M15",
        )
        self.bars: list[Bar] = []

    def modify_sltp(self, **kw: Any) -> Any:
        self.calls.append(kw)
        if self.mode == "raise":
            raise RuntimeError("tunnel down")
        if self.mode == "reject":
            return SimpleNamespace(outcome="rejected", message="Invalid stops")
        if self.mode == "accept":
            self.pos.stop_loss = kw["stop_loss"]
        return SimpleNamespace(outcome="success", message="ok")

    def close_position(self, **kw: Any) -> Any:
        self.calls.append({"close": True, **kw})
        ok = self.mode == "accept"
        return SimpleNamespace(
            outcome="success" if ok else "rejected", message="Invalid request"
        )

    def copy_rates_from_pos(self, *_a: Any) -> list[Any]:
        rows = [
            SimpleNamespace(
                open_time=b.open_time,
                open=b.open,
                high=b.high,
                low=b.low,
                close=b.close,
            )
            for b in self.bars
        ]
        return [*rows, rows[-1]] if rows else []


def _setup(side: str, *, tp_r: int = 2) -> tuple[tle.TrendLiveExecutor, _Broker]:
    broker = _Broker(side, tp_r=tp_r)
    ex = tle.TrendLiveExecutor(
        SimpleNamespace(guarded_manage=broker, mt5_adapter=broker, user_id=uuid4()),
        store=TrendTradeStore(memory_only=True),
    )
    ex.store.claim(
        TrendTrade(
            "k",
            "M15",
            side,
            T0,
            "r",
            entry=D("3500"),
            stop_loss=broker.pos.stop_loss,
            take_profit=broker.pos.take_profit,
            planned_risk_usd=D("10"),
            opened_at=T0,
        )
    )
    ex.store.update("k", status=STATUS_OPEN, order_ticket=9)
    return ex, broker


def _tick(
    ex: tle.TrendLiveExecutor, broker: _Broker, gain: str, minutes: float, **kw: Any
) -> Any:
    """Price at which closing now earns ``gain`` dollars per ounce."""
    px = D("3500") + broker.sign * D(gain)
    bid, ask = (px, px + D("0.5")) if broker.sign == 1 else (px - D("0.5"), px)
    return ex.manage(
        [broker.pos],
        symbol="GOLD",
        bid=bid,
        ask=ask,
        digits=2,
        user_id=uuid4(),
        login=1,
        now=T0 + timedelta(minutes=minutes),
        **kw,
    )


def _state(ex: tle.TrendLiveExecutor) -> tps.PositionState:
    state = ex.states.get("k")
    assert state is not None
    return state


BOTH = pytest.mark.parametrize("side", ["buy", "sell"])


# -- price rules -------------------------------------------------------------
@BOTH
def test_true_breakeven_covers_commission_swap_and_slippage(side: str) -> None:
    kw = {
        "side": side,
        "entry": D("3500"),
        "volume": D("0.02"),
        "money_per_unit_per_lot": D("100"),
    }
    sign = 1 if side == "buy" else -1
    assert exits.true_breakeven(**kw) == D("3500") + sign * D("0.10")
    # $1 commission + $3 swap on 2 oz = $2 per ounce, plus slippage
    level = exits.true_breakeven(**kw, commission_usd=D("-1"), swap_usd=D("-3"))
    assert level == D("3500") + sign * D("2.10")
    # swap that was PAID to the account is not a cost
    assert exits.true_breakeven(**kw, swap_usd=D("5")) == D("3500") + sign * D("0.10")


def _bar(i: int, low: float, high: float) -> Bar:
    return Bar(T0 + timedelta(minutes=15 * i), low, high, low, high)


def test_swing_needs_three_closed_bars_after_it() -> None:
    lows = [10, 9, 8, 5, 8, 9, 10]
    bars = [_bar(i, x, x + 2) for i, x in enumerate(lows)]
    assert exits.confirmed_swing(bars, "buy") == 5
    assert exits.confirmed_swing(bars[:6], "buy") is None


def test_structure_stop_sits_behind_the_swing_and_adds_spread_for_sells() -> None:
    lows = [10, 9, 8, 5, 8, 9, 10]
    bars = [_bar(i, x, x + 2) for i, x in enumerate(lows)]
    found = exits.structure_stop(bars, "buy", spread=D("0.5"))
    assert found is not None
    stop, level, a = found
    assert stop == level - D("0.25") * a
    flipped = [_bar(i, -x - 2, -x) for i, x in enumerate(lows)]
    found = exits.structure_stop(flipped, "sell", spread=D("0.5"))
    assert found is not None
    stop, level, a = found
    assert stop == level + D("0.25") * a + D("0.5")


@pytest.mark.parametrize(
    ("side", "stop", "ok"),
    [("buy", "99", True), ("buy", "99.6", False), ("sell", "101.5", True)],
)
def test_broker_distance(side: str, stop: str, ok: bool) -> None:
    got = exits.broker_accepts(
        side, D(stop), bid=D("100"), ask=D("100.5"), min_distance=D("0.5")
    )
    assert got is ok


# -- classic plan ------------------------------------------------------------
@BOTH
def test_breakeven_is_confirmed_from_the_broker_position(side: str) -> None:
    ex, broker = _setup(side)
    assert _tick(ex, broker, "3", 1) == []
    assert _state(ex).state == tps.PROTECTED
    acts = _tick(ex, broker, "10.5", 2)
    assert acts[0]["outcome"] == "success"
    assert _state(ex).requested_stop and not _state(ex).confirmed_stop
    _tick(ex, broker, "10.6", 3)
    state = _state(ex)
    assert state.state == tps.BE_ACTIVE
    assert state.confirmed_stop and not state.requested_stop
    assert len(broker.calls) == 1  # no duplicate request


@BOTH
def test_stop_never_moves_back(side: str) -> None:
    ex, broker = _setup(side)
    stops = [broker.pos.stop_loss]
    for i, gain in enumerate(["11", "16", "9", "12", "3", "15.5", "1"]):
        _tick(ex, broker, gain, i + 1)
        stops.append(broker.pos.stop_loss)
    moves = [(b - a) * broker.sign for a, b in pairwise(stops)]
    assert min(moves) >= 0
    assert broker.pos.stop_loss == D("3500") + broker.sign * 5


def test_negative_swap_moves_breakeven_further() -> None:
    ex, broker = _setup("buy")
    broker.pos.swap = D("-2")
    _tick(ex, broker, "10.5", 2)
    assert broker.pos.stop_loss == D("3502.10")


def test_accepted_but_not_applied_is_reported_as_error() -> None:
    ex, broker = _setup("buy")
    broker.mode = "ignored"  # says success, position unchanged
    _tick(ex, broker, "10.5", 1)
    _tick(ex, broker, "10.5", 2.5)
    state = _state(ex)
    assert state.state == tps.ERROR
    assert "broker still shows" in state.error
    assert not state.confirmed_stop


def test_rejected_move_backs_off_then_recovers() -> None:
    ex, broker = _setup("buy")
    broker.mode = "reject"
    for i in range(12):  # six minutes of 30-second cycles
        _tick(ex, broker, "10.5", i * 0.5)
    assert 3 <= len(broker.calls) <= 5
    assert _state(ex).state == tps.ERROR
    assert broker.pos.stop_loss == D("3490")
    broker.mode = "accept"
    _tick(ex, broker, "10.5", 30)
    _tick(ex, broker, "10.5", 31)
    assert _state(ex).state == tps.BE_ACTIVE
    assert _state(ex).failures == 0


def test_gateway_error_does_not_break_the_cycle_or_other_trades() -> None:
    ex, broker = _setup("buy")
    broker.mode = "raise"
    acts = _tick(ex, broker, "10.5", 1)
    assert acts[0]["action"] == "error"
    assert not _state(ex).confirmed_stop


def test_refused_stop_move_does_not_delay_the_target_close() -> None:
    ex, broker = _setup("buy")
    broker.mode = "reject"
    _tick(ex, broker, "19", 1)
    broker.mode = "accept"
    acts = _tick(ex, broker, "20.1", 1.2)
    assert acts[0] == {
        "signal_key": "k",
        "action": "target_close",
        "outcome": "success",
    }


def test_missing_broker_stop_is_restored() -> None:
    ex, broker = _setup("sell")
    broker.pos.stop_loss = D("0")
    acts = _tick(ex, broker, "2", 1)
    assert acts[0]["action"] == "restore_stop"
    assert broker.pos.stop_loss == D("3510")


def test_open_trades_are_managed_during_a_database_outage() -> None:
    ex, broker = _setup("buy")
    _tick(ex, broker, "2", 1)

    def down() -> Any:
        raise ConnectionError("db")

    ex.store.open_trades = down  # type: ignore[method-assign]
    _tick(ex, broker, "10.5", 2)
    assert broker.pos.stop_loss > D("3500")


# -- recovery ----------------------------------------------------------------
def test_state_survives_a_restart() -> None:
    ex, broker = _setup("buy")
    _tick(ex, broker, "17", 1)
    saved = tps._from_payload(_state(ex).to_dict())
    again, _ = _setup("buy")
    again.states.save(saved, now=T0)
    again.runtime.guarded_manage = broker
    _tick(again, broker, "6", 5)
    assert _state(again).mfe_r == pytest.approx(1.7)
    assert _state(again).state == tps.BE_ACTIVE


def test_filled_trade_with_a_lost_reply_is_taken_back() -> None:
    ex, broker = _setup("buy")
    ex.store.update("k", status=STATUS_REJECTED, order_ticket=None)
    ex.store._memory["k"].opened_at = datetime.now(UTC)
    ex.reconcile([broker.pos])
    trade = ex.store.open_trades()[0]
    assert trade.order_ticket == 9
    # a manual trade is never adopted
    ex.store.update("k", status=STATUS_REJECTED, order_ticket=None)
    broker.pos.comment = ""
    ex.reconcile([broker.pos])
    assert ex.store.open_trades() == []


# -- structure plan ----------------------------------------------------------
def test_structure_exit_is_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QF_TREND_STRUCTURE_EXIT", raising=False)
    assert tle.exit_plan() == exits.CLASSIC
    monkeypatch.setenv("QF_TREND_STRUCTURE_EXIT", "on")
    assert tle.exit_plan() == exits.STRUCTURE


@BOTH
def test_structure_trails_behind_confirmed_swing(side: str) -> None:
    ex, broker = _setup(side, tp_r=4)
    lows = [3505, 3504, 3503, 3502, 3504, 3506, 3508, 3511]
    s = broker.sign
    broker.bars = [
        _bar(i, *sorted((3500 + s * (x - 3500), 3500 + s * (x - 3498))))
        for i, x in enumerate(lows)
    ]
    assert _tick(ex, broker, "9", 1) == []  # below +1R nothing moves
    acts = _tick(ex, broker, "12", 2)
    assert acts[0]["action"] == "trail"
    locked = (broker.pos.stop_loss - D("3500")) * s
    assert D("0") < locked < D("3")
    _tick(ex, broker, "11", 3)
    assert _state(ex).state == tps.TRAILING
    assert _state(ex).structure_level


def test_structure_reaches_true_breakeven_at_two_r_without_a_swing() -> None:
    ex, broker = _setup("buy", tp_r=4)
    assert _tick(ex, broker, "15", 1) == []
    acts = _tick(ex, broker, "20.5", 2)
    assert acts[0]["action"] == "breakeven"
    assert broker.pos.stop_loss == D("3500.10")


def test_open_trade_keeps_the_plan_it_was_opened_with(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("QF_TREND_STRUCTURE_EXIT", "on")
    ex, broker = _setup("buy")  # opened with a 2R target
    _tick(ex, broker, "10.5", 1)
    assert _state(ex).exit_plan == exits.CLASSIC
    assert broker.pos.stop_loss == D("3500.55")


# -- why no trade ------------------------------------------------------------
def test_each_rejected_breakout_is_counted_once_with_its_reason() -> None:
    ex, _ = _setup("buy")
    diag = {
        "reason": "H4_TREND_DISAGREES",
        "rejected_signals": [{"key": "M15|t|buy", "reason": "H4_TREND_DISAGREES"}],
    }
    for _ in range(5):
        ex.observe(diag)
    rows = {
        (r["kind"], r["reason"]): r["n"] for r in ex.states.report()["no_trade_reasons"]
    }
    assert rows == {
        ("cycle", "H4_TREND_DISAGREES"): 5,
        ("signal", "H4_TREND_DISAGREES"): 1,
    }


def test_gateway_guard_reason_is_kept() -> None:
    exc = RuntimeError(
        "403 Forbidden: {'ok': False, 'code': 'GUARD_MAX_RISK', "
        "'comment': 'gateway guard: planned loss 29.49 exceeds 15.0%'}"
    )
    assert tle.submit_error_text(exc).startswith("GUARD_MAX_RISK: gateway guard")
    assert tle.submit_error_text(ValueError("x")) == "submit_error:ValueError"
