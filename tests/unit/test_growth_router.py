from __future__ import annotations

import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application.services import (
    affiliates as af,
    competitions as cp,
    demo_trial as dt,
    prop_companion as pc,
    qf_connect as qc,
    telegram_webapp as tw,
)
from app.presentation.dependencies.auth import get_current_user
from app.presentation.routers import growth as router_mod
from tests.unit.test_growth_features import _init_data

USER = SimpleNamespace(id=uuid4(), role="trader", email="t@example.com")


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    for mod in (qc, pc, dt, cp, af):
        mod.reset_for_tests()
    monkeypatch.setattr(pc, "_deliver", lambda *_a: None)
    monkeypatch.setattr(dt, "enabled", lambda: True)
    monkeypatch.setattr(cp, "enabled", lambda: True)
    app = FastAPI()
    app.include_router(router_mod.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    return TestClient(app)


def test_trial_endpoints(client: TestClient) -> None:
    assert client.get("/growth/demo-trial").json()["state"] == "available"
    assert client.post("/growth/demo-trial/start").json()["state"] == "active"
    assert client.post("/growth/demo-trial/start").status_code == 409


def test_competition_endpoints(client: TestClient) -> None:
    board = client.get("/growth/competitions/current").json()
    assert "_private" not in board and board["rows"] == []
    me = client.get("/growth/competitions/me").json()
    assert me["joined"] is False and me["eligible_accounts"] == []
    assert client.get("/growth/competitions/2026-13").status_code == 404
    created = qc.create_account(str(USER.id), "demo")
    qc.sync(
        created["key"],
        {"account": {"balance": 1000, "equity": 1000, "trade_mode": "demo"}},
    )
    me = client.get("/growth/competitions/me").json()
    assert me["eligible_accounts"][0]["id"] == created["account"]["id"]
    if board["open_for_entries"]:
        r = client.post(
            "/growth/competitions/join",
            json={"account_id": created["account"]["id"], "display_name": "Tester"},
        )
        assert r.status_code == 200
        assert client.get("/growth/competitions/me").json()["joined"] is True
        assert (
            client.get("/growth/competitions/current").json()["rows"][0]["display_name"]
            == "Tester"
        )


def test_affiliate_endpoints(client: TestClient) -> None:
    assert client.get("/growth/affiliate").json()["joined"] is False
    assert (
        client.post(
            "/growth/affiliate/join",
            json={"payout_method": "usdt_trc20", "payout_destination": "bad"},
        ).status_code
        == 422
    )
    r = client.post(
        "/growth/affiliate/join",
        json={"payout_method": "payoneer", "payout_destination": "me@example.com"},
    )
    assert r.status_code == 200 and r.json()["joined"] is True
    assert client.post("/growth/affiliate/payout").status_code == 409  # below minimum


def test_admin_routes_need_owner(client: TestClient) -> None:
    from app.domain.exceptions.auth import AuthorizationError

    for path in ("/growth/affiliate/admin", "/growth/competitions/2026-11/winners"):
        with pytest.raises(AuthorizationError):
            client.get(path)


def test_telegram_session_flow(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = "42:test"
    monkeypatch.setattr(tw, "bot_token", lambda: token)
    monkeypatch.setattr(
        tw, "linked_user", lambda tid: str(USER.id) if tid == 5 else None
    )
    assert (
        client.post(
            "/growth/telegram/session", json={"init_data": "hash=abc&auth_date=1"}
        ).status_code
        == 401
    )
    unlinked = client.post(
        "/growth/telegram/session",
        json={
            "init_data": _init_data(
                token, {"id": 6, "first_name": "B"}, int(time.time())
            )
        },
    ).json()
    assert unlinked == {"linked": False, "first_name": "B"}
    sess = client.post(
        "/growth/telegram/session",
        json={
            "init_data": _init_data(
                token, {"id": 5, "first_name": "A"}, int(time.time())
            )
        },
    ).json()
    assert sess["linked"] is True
    assert client.get("/growth/telegram/summary").status_code == 401
    r = client.get("/growth/telegram/summary", headers={"X-QF-Tg": sess["session"]})
    assert r.status_code == 200 and "journal" in r.json()
