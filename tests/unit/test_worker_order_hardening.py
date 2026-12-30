from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from services.mt5_worker_agent.gold_symbol import is_usd_gold, resolve_gold_symbol

pytestmark = [pytest.mark.unit]


class FakeMT5:
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    TRADE_ACTION_DEAL, ORDER_TIME_GTC = 1, 0

    def __init__(self, names, *, currency="USD", retcodes=(10009,), stops_level=0):
        self._syms = [
            SimpleNamespace(name=n, trade_mode=4, visible=False) for n in names
        ]
        self.currency = currency
        self.retcodes = list(retcodes)
        self.sent: list[dict] = []
        self.stops_level = stops_level

    def symbols_get(self):
        return self._syms

    def symbol_select(self, name, enable=True):
        return any(s.name == name for s in self._syms)

    def account_info(self):
        return SimpleNamespace(currency=self.currency)

    def symbol_info(self, name):
        return SimpleNamespace(
            volume_min=0.01,
            volume_step=0.01,
            volume_max=50.0,
            digits=2,
            point=0.01,
            trade_stops_level=self.stops_level,
            filling_mode=2,
            trade_exemode=2,
        )

    def symbol_info_tick(self, name):
        return SimpleNamespace(bid=2000.00, ask=2000.30)

    def order_send(self, req):
        self.sent.append(dict(req))
        code = self.retcodes.pop(0) if self.retcodes else 10009
        return SimpleNamespace(
            retcode=code, order=1, deal=2, price=req["price"], comment=""
        )

    def last_error(self):
        return (0, "")


def _run(fake, **kw):
    sys.modules["MetaTrader5"] = fake  # type: ignore[assignment]
    try:
        from services.mt5_worker_agent.mt5_order_execute import execute_market_order

        args = {
            "symbol": "XAUUSD",
            "side": "BUY",
            "volume": "0.037",
            "stop_loss": "1990.00",
            "take_profit": "2020.00",
        }
        args.update(kw)
        return execute_market_order(**args)
    finally:
        sys.modules.pop("MetaTrader5", None)


def test_gold_names() -> None:
    for n in ("XAUUSD", "XAUUSDm", "XAUUSDc", "XAUUSD.a", "XAUUSD#", "GOLD", "GOLD.m"):
        assert is_usd_gold(n), n
    for n in ("XAUEUR", "GOLDEUR", "XAGUSD", "EURUSD"):
        assert not is_usd_gold(n), n


def test_resolves_broker_suffix_and_prefers_cent_on_cent_account() -> None:
    fake = FakeMT5(["EURUSD", "XAUUSDc", "XAUUSDm"])
    assert resolve_gold_symbol(fake, "XAUUSD_i", cent=True) == "XAUUSDc"
    assert resolve_gold_symbol(fake, "XAUUSD_i", cent=False) == "XAUUSDm"
    assert resolve_gold_symbol(FakeMT5(["EURUSD"]), "XAUUSD") is None


def test_order_uses_broker_symbol_and_rounds_volume_down() -> None:
    fake = FakeMT5(["GOLD"])
    r = _run(fake)
    assert r["ok"] and r["symbol"] == "GOLD"
    assert fake.sent[0]["volume"] == 0.03


def test_never_moves_a_passed_stop() -> None:
    fake = FakeMT5(["XAUUSD"])
    r = _run(fake, stop_loss="2001.00")
    assert not r["ok"] and r["error"] == "stop_already_passed" and not fake.sent


def test_stop_too_close_for_broker_is_not_sent() -> None:
    fake = FakeMT5(["XAUUSD"], stops_level=2000)  # 20.00 minimum distance
    r = _run(fake)
    assert r["error"] == "stop_too_close_for_broker" and not fake.sent


def test_requote_retried_once_with_fresh_price() -> None:
    fake = FakeMT5(["XAUUSD"], retcodes=(10004, 10009))
    r = _run(fake)
    assert r["ok"] and len(fake.sent) == 2


def test_volume_below_minimum_is_not_sent() -> None:
    fake = FakeMT5(["XAUUSD"])
    r = _run(fake, volume="0.004")
    assert r["error"] == "volume_below_broker_minimum" and not fake.sent


def test_unsupported_filling_mode_falls_back() -> None:
    fake = FakeMT5(["XAUUSD"], retcodes=(10030, 10009))
    r = _run(fake)
    assert r["ok"] and [s["type_filling"] for s in fake.sent] == [1, 0]


def test_worker_order_delivery_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    from services.mt5_worker_agent.local_supervisor import LocalWorkerSupervisor

    monkeypatch.delenv("QF_WORKER_EXECUTE", raising=False)
    assert LocalWorkerSupervisor._execute_enabled() is True
    monkeypatch.setenv("QF_WORKER_EXECUTE", "off")
    assert LocalWorkerSupervisor._execute_enabled() is False
