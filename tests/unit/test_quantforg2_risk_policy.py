"""QuantForg 2.0 risk policy: env-driven defaults and the drawdown throttle."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from decimal import Decimal

import pytest

from app.domain.institutional_trading import runtime_policy as rp
from app.domain.institutional_trading.owner_live_limits import (
    OWNER_DRAWDOWN_THROTTLE_PCT,
    OWNER_DRAWDOWN_THROTTLE_SCALE,
    max_planned_risk_usd,
)


@pytest.fixture(autouse=True)
def _reset_scale():
    rp.set_risk_scale(Decimal("1"))
    yield
    rp.set_risk_scale(Decimal("1"))


def test_throttle_defaults():
    assert Decimal("10") == OWNER_DRAWDOWN_THROTTLE_PCT
    assert Decimal("0.5") == OWNER_DRAWDOWN_THROTTLE_SCALE


@pytest.mark.parametrize(
    ("equity", "peak", "known", "expected"),
    [
        ("1000", "1000", True, "1"),
        ("950", "1000", True, "1"),
        ("900.01", "1000", True, "1"),
        ("900", "1000", True, "0.5"),
        ("700", "1000", True, "0.5"),
        ("700", "1000", False, "1"),
        ("1100", "1000", True, "1"),
        ("0", "1000", True, "1"),
        ("900", "0", True, "1"),
    ],
)
def test_drawdown_risk_scale(equity, peak, known, expected):
    got = rp.drawdown_risk_scale(Decimal(equity), Decimal(peak), peak_known=known)
    assert got == Decimal(expected)


def test_scale_halves_planned_risk_and_budget():
    token = rp.use_runtime_policy({"max_planned_risk_pct": "1.0"})
    try:
        assert rp.active_max_planned_risk_pct() == Decimal("1.0")
        assert max_planned_risk_usd(Decimal("1000")) == Decimal("10.00")
        rp.set_risk_scale(Decimal("0.5"))
        assert rp.active_max_planned_risk_pct() == Decimal("0.50")
        assert max_planned_risk_usd(Decimal("1000")) == Decimal("5.00")
        rp.set_risk_scale(Decimal("1"))
        assert max_planned_risk_usd(Decimal("1000")) == Decimal("10.00")
    finally:
        rp.reset_runtime_policy(token)


@pytest.mark.parametrize("bad", ["0", "-1", "2", "NaN"])
def test_invalid_scale_is_ignored(bad):
    rp.set_risk_scale(Decimal(bad))
    assert rp.active_risk_scale() == Decimal("1")


def test_production_env_defaults_apply():
    """With the QF_DEFAULT_* variables set, the defaults are the 2.0 values."""
    env = dict(os.environ)
    env.update(
        {
            "QF_DEFAULT_RISK_PCT": "1.0",
            "QF_DEFAULT_AGGREGATE_RISK_PCT": "2.0",
            "QF_DEFAULT_DAILY_LOSS_PCT": "3.0",
            "QF_DEFAULT_MAX_POSITIONS": "2",
            "QF_DEFAULT_MAX_LOT": "0.03",
            "QF_DEFAULT_MAX_SPREAD": "0.80",
        }
    )
    code = (
        "import json\n"
        "from app.domain.institutional_trading import owner_live_limits as o\n"
        "from app.domain.institutional_trading import runtime_policy as rp\n"
        "print(json.dumps({'risk': str(rp.active_max_planned_risk_pct()),"
        " 'book': str(rp.active_max_aggregate_open_risk_pct()),"
        " 'daily': str(rp.active_daily_loss_pct()),"
        " 'pos': rp.active_max_open_positions(),"
        " 'lot': str(rp.active_max_lot()),"
        " 'usd': str(o.max_planned_risk_usd(1000))}))\n"
    )
    out = subprocess.run(  # noqa: S603 - fixed interpreter and code
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    got = json.loads(out.stdout.strip().splitlines()[-1])
    assert got == {
        "risk": "1.0",
        "book": "2.0",
        "daily": "3.0",
        "pos": 2,
        "lot": "0.03",
        "usd": "10.00",
    }
