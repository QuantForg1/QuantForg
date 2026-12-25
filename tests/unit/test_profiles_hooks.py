from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application.services import (
    alert_hooks as ah,
    public_profiles as pp,
    qf_connect as qc,
    trader_habits as th,
)
from app.presentation.dependencies.auth import get_current_user
from app.presentation.routers import traders

USER = SimpleNamespace(id=uuid4(), role="trader")


@pytest.fixture(autouse=True)
def _reset(monkeypatch: pytest.MonkeyPatch) -> None:
    for m in (qc, pp, ah, th):
        m.reset_for_tests()
    monkeypatch.setattr(ah, "_deliver", lambda *_a: None)


def _trade(i: int, net: float, when: datetime) -> dict[str, object]:
    return {
        "ticket": str(i),
        "symbol": "XAUUSD",
        "side": "buy",
        "volume": 0.1,
        "open_time": (when - timedelta(minutes=20)).isoformat(),
        "close_time": when.isoformat(),
        "profit": net,
        "commission": 0,
        "swap": 0,
        "sl": 3990,
    }


def test_handles_and_public_stats() -> None:
    for bad in ("ab", "_x1", "QuantForgPro", "admin", "a b c"):
        with pytest.raises(pp.ProfileError):
            pp.clean_handle(bad)
    assert pp.clean_handle("@Kigali_Gold") == "kigali_gold"
    s = pp.public_stats(
        [
            {"close_time": "2026-11-02", "net": 50},
            {"close_time": "2026-11-03", "net": -25},
            {"close_time": "2026-12-01", "net": 75},
        ],
        1100,
        False,
    )
    # start balance = 1100 - 100 = 1000
    assert (
        s["return_pct"] == 10.0 and s["win_rate"] == 66.7 and s["profit_factor"] == 5.0
    )
    assert s["monthly_pct"] == [
        {"month": "2026-11", "pct": 2.5},
        {"month": "2026-12", "pct": 7.5},
    ]
    assert "net" not in s


def test_profile_flow_and_privacy() -> None:
    uid = str(USER.id)
    created = qc.create_account(uid, "Exness demo")
    acc = created["account"]["id"]
    qc.sync(
        created["key"],
        {
            "account": {
                "balance": 1100,
                "equity": 1100,
                "trade_mode": "demo",
                "currency": "USD",
            }
        },
    )
    now = datetime.now(UTC)
    qc.upsert_trades(
        uid,
        acc,
        [
            _trade(1, 60, now - timedelta(days=2)),
            _trade(2, 40, now - timedelta(days=1)),
        ],
    )
    with pytest.raises(pp.ProfileError):
        pp.save_settings(uid, {"handle": "kigali_gold", "enabled": True})
    pp.save_settings(
        uid, {"handle": "kigali_gold", "enabled": False, "account_id": acc}
    )
    assert pp.public_profile("kigali_gold") is None  # not public yet
    pp.save_settings(uid, {"handle": "kigali_gold", "enabled": True, "account_id": acc})
    with pytest.raises(pp.ProfileError):
        pp.save_settings("someone-else", {"handle": "kigali_gold"})
    out = pp.public_profile("KIGALI_GOLD")
    assert (
        out is not None
        and out["account"]["verified"]
        and out["account"]["type"] == "demo"
    )
    assert out["stats"]["return_pct"] == 10.0 and out["account"]["currency"] is None
    assert "net" not in out["stats"] and "balance" not in str(out)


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
    assert c.get("/traders/nobody").status_code == 404
