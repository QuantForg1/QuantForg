from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application.services import prop_companion as pc, qf_connect as qc
from app.presentation.dependencies.auth import get_current_user
from app.presentation.routers import connect as router_mod
from tests.unit.test_qf_connect import MT5_HTML, ea_payload

USER = SimpleNamespace(id=uuid4(), role="trader", email="t@example.com")


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    qc.reset_for_tests()
    pc.reset_for_tests()
    router_mod._LAST_SYNC.clear()
    monkeypatch.setattr(pc, "_deliver", lambda *_a: None)
    app = FastAPI()
    app.include_router(router_mod.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    return TestClient(app)


def test_link_sync_and_journal(client: TestClient) -> None:
    r = client.post("/connect/accounts", json={"label": "My demo"})
    assert r.status_code == 200
    key = r.json()["key"]
    assert client.post("/connect/sync", json={}).status_code == 401
    assert (
        client.post(
            "/connect/sync", headers={"X-QF-Key": "qfc_nope"}, json=ea_payload(1, 1, 1)
        ).status_code
        == 401
    )
    trade = {
        "ticket": "1",
        "symbol": "XAUUSD",
        "side": "buy",
        "volume": 0.1,
        "open_time": "2026.12.04 09:00:00",
        "open_price": 4000,
        "close_time": "2026.12.04 09:30:00",
        "close_price": 4010,
        "profit": 100,
        "commission": -0.7,
        "swap": 0,
    }
    ok = client.post(
        "/connect/sync",
        headers={"X-QF-Key": key},
        json=ea_payload(1100, 1100, 1000, [trade]),
    )
    assert ok.status_code == 200 and ok.json()["added"] == 1
    # Too fast a second sync is refused politely.
    assert (
        client.post(
            "/connect/sync",
            headers={"X-QF-Key": key},
            json=ea_payload(1100, 1100, 1000),
        ).status_code
        == 429
    )
    j = client.get("/connect/trades?days=10000").json()
    assert j["stats"]["trades"] == 1 and j["trades"][0]["net"] == 99.3
    accs = client.get("/connect/accounts").json()["accounts"]
    assert accs[0]["trade_mode"] == "demo" and "key_hash" not in accs[0]


def test_upload_statement_and_errors(client: TestClient) -> None:
    files = {"file": ("ReportHistory.html", MT5_HTML.encode("utf-16"), "text/html")}
    r = client.post("/connect/import", files=files)
    assert r.status_code == 200, r.text
    assert r.json()["added"] == 2
    bad = client.post(
        "/connect/import", files={"file": ("x.csv", b"a,b\n1,2\n", "text/csv")}
    )
    assert bad.status_code == 422 and "columns" in bad.json()["detail"]


def test_prop_endpoints(client: TestClient) -> None:
    acc = client.post("/connect/accounts", json={"label": "Challenge"}).json()[
        "account"
    ]
    assert len(client.get("/connect/prop/presets").json()["presets"]) >= 4
    bad = client.post("/connect/prop", json={"account_id": acc["id"], "size": "x"})
    assert bad.status_code == 422
    ok = client.post(
        "/connect/prop",
        json={
            "account_id": acc["id"],
            "name": "P1",
            "size": 50000,
            "target_pct": 8,
            "daily_loss_pct": 5,
            "max_loss_pct": 10,
            "min_days": 0,
        },
    )
    assert ok.status_code == 200
    lst = client.get("/connect/prop").json()["challenges"]
    assert lst[0]["status"]["state"] == "waiting"
    assert client.delete(f"/connect/prop/{lst[0]['id']}").json()["ok"]


def test_ea_download(client: TestClient) -> None:
    r = client.get("/connect/ea")
    assert r.status_code == 200
    assert (
        "QuantForg Connect" in r.text
        and "OrderSend" not in r.text
        and "CTrade" not in r.text
    )
