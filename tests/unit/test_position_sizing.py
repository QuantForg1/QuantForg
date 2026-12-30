from __future__ import annotations

from decimal import Decimal as D

import pytest

from app.domain.multi_account.position_sizing import (
    is_cent_currency,
    money_per_price_unit,
    size_for_account,
)

pytestmark = [pytest.mark.unit]


def _snap(**kw):
    base = {
        "equity": "5000",
        "bid": "2000.00",
        "ask": "2000.30",
        "contract_size": "100",
        "tick_value": "1",
        "tick_size": "0.01",
        "volume_min": "0.01",
        "volume_step": "0.01",
        "volume_max": "100",
        "currency": "USD",
    }
    base.update(kw)
    return base


def test_usd_account_sizes_from_equity_and_stop() -> None:
    r = size_for_account(
        snapshot=_snap(), risk_pct=D("1"), entry=D("2000.30"), stop_loss=D("1990.30")
    )
    # (10 + 0.30 spread + 0.10 slip) x 100 = 1040 per lot; 48.5 / 1040 -> 0.04
    assert r.ok and r.lots == D("0.04")
    assert r.planned_loss <= D("50")


def test_small_usd_account_is_skipped_not_forced() -> None:
    r = size_for_account(
        snapshot=_snap(equity="50"),
        risk_pct=D("1"),
        entry=D("2000.30"),
        stop_loss=D("1990.30"),
    )
    assert not r.ok and r.reason == "MIN_LOT_ABOVE_RISK_BUDGET"
    assert r.planned_loss == D("10.40")  # what one minimum lot would risk


def test_cent_account_trades_small_capital_at_one_percent() -> None:
    # $50 = 5,000 US cents; a cent lot is worth 1 USC per 0.01 tick.
    snap = _snap(equity="5000", currency="USC", tick_value="1", tick_size="0.01")
    r = size_for_account(
        snapshot=snap, risk_pct=D("1"), entry=D("2000.30"), stop_loss=D("1990.30")
    )
    assert r.ok and r.lots == D("0.04")
    assert r.planned_loss / D("5000") <= D("0.01")  # under 1% of the account


def test_cent_account_without_tick_data_is_refused() -> None:
    snap = _snap(currency="USC", tick_value=None, tick_size=None)
    assert money_per_price_unit(snap) == (None, "CENT_ACCOUNT_TICK_VALUE_MISSING")
    r = size_for_account(
        snapshot=snap, risk_pct=D("1"), entry=D("2000.30"), stop_loss=D("1990.30")
    )
    assert not r.ok and r.reason == "CENT_ACCOUNT_TICK_VALUE_MISSING"


def test_max_lot_caps_exposure_in_standard_lots() -> None:
    r = size_for_account(
        snapshot=_snap(equity="1000000"),
        risk_pct=D("1"),
        entry=D("2000.30"),
        stop_loss=D("1990.30"),
        max_standard_lots=D("0.03"),
    )
    assert r.lots == D("0.03")


def test_cent_detection() -> None:
    assert is_cent_currency("USC") and is_cent_currency("US Cent")
    assert not is_cent_currency("USD") and not is_cent_currency("")


def test_guard_blocks_cent_account_without_tick_value() -> None:
    from datetime import UTC, datetime
    from uuid import uuid4

    from app.application.services.multi_account_owner_guard import evaluate_worker_entry

    snap = _snap(
        currency="USC",
        tick_value=None,
        tick_size=None,
        balance="5000",
        trade_mode="demo",
        captured_at=datetime.now(UTC).isoformat(),
        open_positions=0,
    )
    res = evaluate_worker_entry(
        snapshot=snap,
        claimed_environment="demo",
        user_id=uuid4(),
        symbol="XAUUSDc",
        side="BUY",
        volume="0.01",
        entry="2000.30",
        stop_loss="1990.30",
        take_profit="2020.30",
    )
    assert "cent_account_tick_value_missing" in res.reasons
