from __future__ import annotations

import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application.services import (
    affiliates as af,
    demo_trial as dt,
    qf_connect as qc,
    telegram_webapp as tw,
)
from app.presentation.dependencies.auth import get_current_user
from app.presentation.routers import growth as router_mod
from tests.unit.test_growth_features import _init_data

USER = SimpleNamespace(id=uuid4(), role="trader", email="t@example.com")


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    for mod in (qc, dt, af):
        mod.reset_for_tests()
    monkeypatch.setattr(dt, "enabled", lambda: True)
    app = FastAPI()
    app.include_router(router_mod.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    return TestClient(app)


def test_trial_endpoints(client: TestClient) -> None:
    assert client.get("/growth/demo-trial").json()["state"] == "available"
    assert client.post("/growth/demo-trial/start").json()["state"] == "active"
    assert client.post("/growth/demo-trial/start").status_code == 409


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

    for path in ("/growth/affiliate/admin",):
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
