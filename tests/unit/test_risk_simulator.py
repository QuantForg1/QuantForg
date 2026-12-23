from app.application.services.risk_simulator import run


def test_small_account_low_risk_cannot_trade():
    r = run(1000.0, 0.5, 3.0)
    assert r["share_of_signals_tradable"] < 0.1
    assert r["one_year"]["trades_taken_avg"] < 60


def test_more_risk_more_drawdown():
    low = run(1000.0, 1.0, 3.0)["one_year"]["max_drawdown_median_pct"]
    high = run(1000.0, 2.0, 6.0)["one_year"]["max_drawdown_median_pct"]
    assert high > low


def test_payload_explains_method():
    r = run(5000.0, 1.0, 3.0)
    assert "Not a forecast" in r["method"]
    assert r["risk_per_trade_usd"] == 50.0
