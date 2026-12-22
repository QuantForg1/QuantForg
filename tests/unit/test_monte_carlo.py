from app.domain.institutional_trading.trend_following.monte_carlo import (
    MCConfig,
    simulate,
)


def test_reproducible_and_sane():
    rs = [2.0, -1.0, -1.0] * 100  # avg R 0
    a = simulate(rs, MCConfig(paths=200, seed=1))
    b = simulate(rs, MCConfig(paths=200, seed=1))
    assert a == b
    assert 0 <= a["prob_depletion"] <= 1
    assert a["max_drawdown_pct"]["p95"] >= a["max_drawdown_pct"]["median"]


def test_min_lot_skips_trades_on_small_accounts():
    rs = [2.0, -1.0, -1.0, 2.0] * 50
    r = simulate(
        rs,
        MCConfig(paths=100, risk_pct=0.5, start_equity=1000),
        min_risk_by_trade=[14.0] * 200,
    )
    assert r["avg_trades_taken"] < 10  # $5 budget < $14 one-lot risk


def test_insufficient_sample():
    assert simulate([1.0] * 10, MCConfig())["status"] == "INSUFFICIENT_DATA"
