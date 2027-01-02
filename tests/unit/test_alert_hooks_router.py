from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application.services import (
    alert_hooks as ah,
    qf_connect as qc,
    trader_habits as th,
)
from app.presentation.dependencies.auth import get_current_user
from app.presentation.routers import traders

USER = SimpleNamespace(id=uuid4(), role="trader")


@pytest.fixture(autouse=True)
def _reset(monkeypatch: pytest.MonkeyPatch) -> None:
    for m in (qc, ah, th):
        m.reset_for_tests()
    monkeypatch.setattr(ah, "_deliver", lambda *_a: None)


def test_hooks_parse_rate_and_routes() -> None:
    assert ah.parse(b"XAUUSD crossed 4000\nRSI 72") == ("XAUUSD crossed 4000", "RSI 72")
    title, body = ah.parse(
        b'{"ticker":"XAUUSD","action":"buy","price":4012.5,"message":"Breakout"}'
    )
    assert title == "XAUUSD buy" and "Breakout" in body and "price: 4012.5" in body
    with pytest.raises(ah.HookError):
        ah.parse(b"   ")
    app = FastAPI()
    app.include_router(traders.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    c = TestClient(app)
    assert c.get("/hooks/me").json()["enabled"] is False
    tok = c.post("/hooks/me/rotate").json()["token"]
    assert c.post(f"/hooks/tv/{tok}", content=b"Gold alert").json() == {"ok": True}
    assert c.post("/hooks/tv/qfh_nope", content=b"x").status_code == 404
    ev = c.get("/hooks/me").json()["events"]
    assert ev[0]["title"] == "Gold alert"
    new = c.post("/hooks/me/rotate").json()["token"]
    assert c.post(f"/hooks/tv/{tok}", content=b"x").status_code == 404  # old URL stops
    for _ in range(ah.RATE_PER_MIN - 1):
        c.post(f"/hooks/tv/{new}", content=b"x")
    assert c.post(f"/hooks/tv/{new}", content=b"x").status_code == 429
