from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from app.application.services import (
    broker_sync as bs,
    prop_companion as pc,
    qf_connect as qc,
)

DEALS = [
    {
        "id": "1",
        "type": "DEAL_TYPE_BALANCE",
        "profit": 1000,
        "time": "2026-12-01T00:00:00Z",
    },
    {
        "id": "2",
        "type": "DEAL_TYPE_BUY",
        "entryType": "DEAL_ENTRY_IN",
        "positionId": "77",
        "symbol": "XAUUSD",
        "volume": 0.2,
        "price": 4000,
        "commission": -1.4,
        "swap": 0,
        "profit": 0,
        "time": "2026-12-22T08:00:00Z",
    },
    {
        "id": "3",
        "type": "DEAL_TYPE_SELL",
        "entryType": "DEAL_ENTRY_OUT",
        "positionId": "77",
        "symbol": "XAUUSD",
        "volume": 0.1,
        "price": 4010,
        "commission": -0.7,
        "swap": 0,
        "profit": 100,
        "time": "2026-12-22T09:00:00Z",
    },
    {
        "id": "4",
        "type": "DEAL_TYPE_SELL",
        "entryType": "DEAL_ENTRY_OUT",
        "positionId": "77",
        "symbol": "XAUUSD",
        "volume": 0.1,
        "price": 4020,
        "commission": -0.7,
        "swap": -0.5,
        "profit": 200,
        "time": "2026-12-22T10:00:00Z",
    },
    {
        "id": "5",
        "type": "DEAL_TYPE_SELL",
        "entryType": "DEAL_ENTRY_IN",
        "positionId": "88",
        "symbol": "EURUSD",
        "volume": 1,
        "price": 1.1,
        "profit": 0,
        "time": "2026-12-23T10:00:00Z",
    },
]


class Fake:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.state = {
            "state": "DEPLOYED",
            "connectionStatus": "CONNECTED",
            "region": "london",
        }
        self.reject: str | None = None
        self.pending = 1

    def __call__(self, req: httpx.Request) -> httpx.Response:
        assert req.headers["auth-token"] == "tok"
        url = str(req.url)
        if req.method == "POST" and url.endswith("/users/current/accounts"):
            assert len(req.headers["transaction-id"]) == 32
            if self.reject:
                return httpx.Response(
                    400,
                    json={
                        "error": "ValidationError",
                        "message": "x",
                        "details": {
                            "code": self.reject,
                            "serversByBrokers": {"Exness": ["Exness-MT5Trial9"]},
                        },
                    },
                )
            if self.pending:
                self.pending -= 1
                return httpx.Response(202, headers={"retry-after": "0"})
            self.created.append(dict(__import__("json").loads(req.content)))
            return httpx.Response(201, json={"id": "ma-1", "state": "DEPLOYED"})
        if req.method == "DELETE":
            return httpx.Response(204)
        if "mt-provisioning" in url:
            return httpx.Response(200, json=self.state)
        assert "mt-client-api-v1.london" in url
        if url.endswith("/account-information"):
            return httpx.Response(
                200,
                json={
                    "login": 123456,
                    "server": "Exness-MT5Trial9",
                    "broker": "Exness",
                    "currency": "USD",
                    "type": "ACCOUNT_TRADE_MODE_DEMO",
                    "balance": 1300,
                    "equity": 1310,
                    "margin": 20,
                },
            )
        if url.endswith("/positions"):
            return httpx.Response(
                200,
                json=[
                    {
                        "id": "88",
                        "type": "POSITION_TYPE_SELL",
                        "symbol": "EURUSD",
                        "volume": 1,
                        "openPrice": 1.1,
                        "stopLoss": 1.11,
                        "profit": 10,
                        "time": "2026-12-23T10:00:00Z",
                    }
                ],
            )
        if "/history-deals/time/" in url:
            return httpx.Response(200, json=DEALS)
        return httpx.Response(404)


@pytest.fixture()
def fake(monkeypatch: pytest.MonkeyPatch) -> Fake:
    qc.reset_for_tests()
    pc.reset_for_tests()
    bs._LAST_LINK.clear()
    monkeypatch.setenv("METAAPI_TOKEN", "tok")
    monkeypatch.setattr(pc, "_deliver", lambda *_a: None)
    _real_sleep = asyncio.sleep
    monkeypatch.setattr(bs, "_sleep", lambda *_a: _real_sleep(0))
    return Fake()


def _client(f: Fake) -> bs.MetaApiClient:
    return bs.MetaApiClient(httpx.AsyncClient(transport=httpx.MockTransport(f)))


def test_deals_to_trades_only_closed_positions() -> None:
    trades = bs.deals_to_trades(DEALS)
    assert len(trades) == 1
    t = trades[0]
    assert t["ticket"] == "77" and t["side"] == "buy" and t["volume"] == 0.2
    assert (
        t["close_price"] == 4015.0
        and t["profit"] == 300
        and t["commission"] == -2.8
        and t["swap"] == -0.5
    )
    assert t["close_time"] == "2026-12-22T10:00:00Z"


def test_link_and_sync(fake: Fake) -> None:
    acc = asyncio.run(
        bs.link(
            "u1",
            label="",
            login="123456",
            password="investor-pw",
            server="Exness-MT5Trial9",
            client=_client(fake),
        )
    )
    assert acc["source"] == "direct" and fake.created[0]["password"] == "investor-pw"
    raw = qc._raw_account(acc["id"])
    assert (
        raw is not None
        and raw["provider_ref"] == "ma-1"
        and raw["provider_region"] == "london"
    )
    assert "password" not in str(raw)  # never stored
    status = asyncio.run(
        bs.sync_account(
            raw, client=_client(fake), now=datetime(2026, 12, 23, 12, tzinfo=UTC)
        )
    )
    assert status == "ok"
    a = qc.get_account("u1", acc["id"])
    assert a is not None
    assert (
        a["balance"] == 1300 and a["trade_mode"] == "demo" and a["company"] == "Exness"
    )
    assert a["positions"][0]["side"] == "sell" and a["sync_status"] == "ok"
    trades = qc.list_trades("u1", days=3650)
    assert len(trades) == 1 and trades[0]["net"] == 296.7
    # Second sync does not duplicate trades.
    raw = qc._raw_account(acc["id"])
    asyncio.run(
        bs.sync_account(
            raw, client=_client(fake), now=datetime(2026, 12, 23, 12, 1, tzinfo=UTC)
        )
    )
    assert len(qc.list_trades("u1", days=3650)) == 1
    with pytest.raises(bs.BrokerSyncError):
        asyncio.run(
            bs.link(
                "u1",
                label="",
                login="123456",
                password="x" * 8,
                server="exness-mt5trial9",
                client=_client(fake),
            )
        )


def test_errors_and_states(fake: Fake, monkeypatch: pytest.MonkeyPatch) -> None:
    fake.reject = "E_AUTH"
    with pytest.raises(bs.BrokerSyncError) as e:
        asyncio.run(
            bs.link(
                "u2",
                label="",
                login="555555",
                password="wrongpw",
                server="Exness-MT5Trial9",
                client=_client(fake),
            )
        )
    assert e.value.code == "auth"
    fake.reject = "E_SRV_NOT_FOUND"
    with pytest.raises(bs.BrokerSyncError) as e:
        asyncio.run(
            bs.link(
                "u2",
                label="",
                login="555555",
                password="wrongpw",
                server="Exnes",
                client=_client(fake),
            )
        )
    assert "Exness-MT5Trial9" in e.value.message
    with pytest.raises(bs.BrokerSyncError):
        asyncio.run(
            bs.link(
                "u2",
                label="",
                login="abc",
                password="pw12",
                server="X1",
                client=_client(fake),
            )
        )
    fake.reject = None
    acc = asyncio.run(
        bs.link(
            "u3",
            label="Mine",
            login="999999",
            password="pw123456",
            server="Exness-MT5Trial9",
            client=_client(fake),
        )
    )
    fake.state = {"state": "DEPLOYED", "connectionStatus": "DISCONNECTED_FROM_BROKER"}
    raw = qc._raw_account(acc["id"])
    assert asyncio.run(bs.sync_account(raw, client=_client(fake))) == "broker_offline"
    fake.state = {"state": "DEPLOYING", "connectionStatus": "DISCONNECTED"}
    assert asyncio.run(bs.sync_account(raw, client=_client(fake))) == "connecting"
    monkeypatch.delenv("METAAPI_TOKEN")
    with pytest.raises(bs.BrokerSyncError) as e:
        asyncio.run(
            bs.link(
                "u4",
                label="",
                login="111111",
                password="pw123456",
                server="S1",
                client=_client(fake),
            )
        )
    assert e.value.code == "unavailable"
