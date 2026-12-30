from decimal import Decimal

import pytest

from app.domain.multi_account import small_account
from app.domain.multi_account.position_sizing import size_for_account


def _snap(**kw):
    base = {
        "equity": "100",
        "bid": "4000.00",
        "ask": "4000.30",
        "currency": "USD",
        "tick_value": "1",
        "tick_size": "0.01",
        "volume_min": "0.01",
        "volume_step": "0.01",
        "volume_max": "100",
        "open_positions": 0,
    }
    base.update(kw)
    return base


@pytest.fixture
def setting(monkeypatch):
    values: dict[str, str] = {}
    monkeypatch.setattr(small_account, "_setting", lambda n: values.get(n, ""))
    return values


def test_off_skips_trade(setting):
    r = size_for_account(
        snapshot=_snap(),
        risk_pct=Decimal("1"),
        entry=Decimal("4000.30"),
        stop_loss=Decimal("3992.30"),
    )
    assert r.lots == 0 and r.reason == "MIN_LOT_ABOVE_RISK_BUDGET"


def test_on_takes_one_min_lot_within_limit(setting):
    setting["QF_SMALL_ACCOUNT_MIN_LOT"] = "on"
    r = size_for_account(
        snapshot=_snap(),
        risk_pct=Decimal("1"),
        entry=Decimal("4000.30"),
        stop_loss=Decimal("3992.30"),
    )
    assert r.ok and r.lots == Decimal("0.01")
    assert r.planned_loss <= Decimal("15")


def test_on_still_refuses_when_loss_too_big_or_position_open(setting):
    setting["QF_SMALL_ACCOUNT_MIN_LOT"] = "on"
    wide = size_for_account(
        snapshot=_snap(),
        risk_pct=Decimal("1"),
        entry=Decimal("4000.30"),
        stop_loss=Decimal("3975.00"),
    )
    assert wide.lots == 0
    busy = size_for_account(
        snapshot=_snap(open_positions=1),
        risk_pct=Decimal("1"),
        entry=Decimal("4000.30"),
        stop_loss=Decimal("3992.30"),
    )
    assert busy.lots == 0


def test_limit_capped_at_20(setting):
    setting["QF_SMALL_ACCOUNT_MIN_LOT"] = "on"
    setting["QF_SMALL_ACCOUNT_MAX_RISK_PCT"] = "50"
    assert small_account.small_account_max_risk_pct() == Decimal("20")
    assert small_account.min_lot_allowance_pct(Decimal("0.02"), Decimal("0.01")) is None
