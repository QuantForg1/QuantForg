from app.domain.trading.gold_only import is_gold_symbol, pick_gold_broker_symbol


def test_gold_names_across_brokers():
    for name in (
        "XAUUSD",
        "XAUUSDm",
        "XAUUSD.a",
        "XAUUSD_i",
        "GOLD",
        "GOLD.m",
        "GOLDm#",
        "GOLD+",
    ):
        assert is_gold_symbol(name), name
    for name in ("GOLDEUR", "GOLD.EUR", "XAGUSD", "EURUSD", "GOLDMINERS"):
        assert not is_gold_symbol(name), name


def test_pick_prefers_tradeable_xau_then_gold():
    rows = [
        {"code": "GOLD", "trade_mode": 4},
        {"code": "GOLDEUR", "trade_mode": 4},
        {"code": "EURUSD", "trade_mode": 4},
    ]
    assert pick_gold_broker_symbol(rows) == "GOLD"
    rows.append({"code": "XAUUSD.x", "trade_mode": 3})
    assert pick_gold_broker_symbol(rows) == "GOLD"
    rows.append({"code": "XAUUSDm", "trade_mode": 4})
    assert pick_gold_broker_symbol(rows) == "XAUUSDm"
    assert pick_gold_broker_symbol([{"code": "EURUSD"}]) == ""
