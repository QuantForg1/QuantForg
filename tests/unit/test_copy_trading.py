from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest

from app.application.services import copy_trading as ct

pytestmark = [pytest.mark.unit]

PHRASE = ct.CONFIRM_PHRASE


@pytest.fixture(autouse=True)
def _clean() -> Any:
    ct.reset_for_tests()
    yield
    ct.reset_for_tests()


def _account(mode: str = "demo", login: str = "1001") -> dict[str, Any]:
    return {
        "login": login,
        "server": "Broker-Demo",
        "company": "Broker Ltd",
        "currency": "USD",
        "trade_mode": mode,
        "balance": 1000,
        "equity": 1000,
        "ea_version": "1.00",
    }


def _confirmed(ref: str = "sig:abc", ticket: str | None = "555") -> dict[str, Any]:
    return {
        "event": "SIGNAL_CONFIRMED",
        "event_id": f"signal:{ref}",
        "bind_signal": ref,
        "bind_ticket": ticket,
        "fields": {
            "symbol": "XAUUSD",
            "direction": "BUY",
            "entry": "2650.50",
            "stop_loss": "2645.00",
            "take_profit": "2662.00",
        },
    }


def test_confirmed_signal_is_recorded_once_and_lifecycle_follows() -> None:
    assert ct.record_public_notices([_confirmed()]) == 1
    assert ct.record_public_notices([_confirmed()]) == 0  # deduped
    sigs = ct.recent_signals(include_test=False)
    assert len(sigs) == 1 and sigs[0]["side"] == "BUY" and sigs[0]["status"] == "open"
    move = {
        "event": "BREAKEVEN_SET",
        "reply_ticket": "555",
        "fields": {"stop_loss": "2650.50", "take_profit": "2662.00"},
    }
    assert ct.record_public_notices([move]) == 1
    assert ct.recent_signals(include_test=False)[0]["sl"] == 2650.5
    close = {"event": "TAKE_PROFIT", "reply_ticket": "555", "fields": {}}
    assert ct.record_public_notices([close]) == 1
    sig = ct.recent_signals(include_test=False)[0]
    assert sig["status"] == "closed" and sig["close_reason"] == "take_profit"


def test_invalid_or_non_gold_signals_are_ignored() -> None:
    bad = _confirmed("sig:bad")
    bad["fields"]["stop_loss"] = "2660"  # stop above entry on a BUY
    other = _confirmed("sig:eur")
    other["fields"]["symbol"] = "EURUSD"
    assert ct.record_public_notices([bad, other]) == 0
    assert ct.recent_signals(include_test=True) == []


def test_demo_follower_can_copy_and_real_needs_both_switches() -> None:
    uid = str(uuid4())
    created = ct.create_follower(uid, "Demo")
    key = created["key"]
    assert key.startswith("qfcp_")
    ct.record_public_notices([_confirmed()])

    demo = ct.ea_poll(key, _account("demo"))
    assert demo["trade_allowed"] is True and len(demo["signals"]) == 1

    real = ct.ea_poll(key, _account("real"))
    assert real["trade_allowed"] is False and real["reason"] == "LIVE_NOT_OPEN"

    with pytest.raises(ct.CopyError):
        ct.set_control(actor="owner", live_enabled=True, confirmation_phrase="yes")
    ct.set_control(actor="owner", live_enabled=True, confirmation_phrase=PHRASE)
    assert ct.ea_poll(key, _account("real"))["reason"] == "LIVE_NOT_ACKNOWLEDGED"

    fid = created["follower"]["id"]
    with pytest.raises(ct.CopyError):
        ct.acknowledge_live(uid, fid, "ok")
    ct.acknowledge_live(uid, fid, PHRASE)
    assert ct.ea_poll(key, _account("real"))["trade_allowed"] is True

    # A different login on the same key must be acknowledged again.
    assert ct.ea_poll(key, _account("real", login="2002"))["trade_allowed"] is False


def test_owner_pause_and_customer_pause_block_new_trades() -> None:
    uid = str(uuid4())
    created = ct.create_follower(uid, "Demo")
    ct.set_control(actor="owner", enabled=False)
    assert ct.ea_poll(created["key"], _account())["reason"] == "COPY_PAUSED"
    ct.set_control(actor="owner", enabled=True)
    ct.update_follower(uid, created["follower"]["id"], enabled=False)
    assert ct.ea_poll(created["key"], _account())["reason"] == "FOLLOWER_PAUSED"


def test_risk_limits_are_capped() -> None:
    uid = str(uuid4())
    fid = ct.create_follower(uid, "A")["follower"]["id"]
    for kwargs in (
        {"risk_pct": 2.5},
        {"risk_pct": 0.0},
        {"daily_loss_pct": 20},
        {"max_lot": 0},
    ):
        with pytest.raises(ct.CopyError):
            ct.update_follower(uid, fid, **kwargs)
    f = ct.update_follower(uid, fid, risk_pct=0.5, max_lot=0.2, daily_loss_pct=3)
    assert (f["risk_pct"], f["max_lot"], f["daily_loss_pct"]) == (0.5, 0.2, 3)


def test_test_signals_reach_demo_accounts_only() -> None:
    uid = str(uuid4())
    key = ct.create_follower(uid, "A")["key"]
    ct.set_control(actor="owner", live_enabled=True, confirmation_phrase=PHRASE)
    ct.publish_test_signal(side="SELL", entry=2650, sl=2656, tp=2640)
    assert len(ct.ea_poll(key, _account("demo"))["signals"]) == 1
    assert ct.ea_poll(key, _account("real"))["signals"] == []
    with pytest.raises(ct.CopyError):
        ct.publish_test_signal(side="SELL", entry=2650, sl=2640, tp=2660)


def test_unknown_key_and_ownership() -> None:
    with pytest.raises(PermissionError):
        ct.ea_poll("qfcp_nope", _account())
    uid = str(uuid4())
    fid = ct.create_follower(uid, "A")["follower"]["id"]
    with pytest.raises(ct.CopyError):
        ct.update_follower(str(uuid4()), fid, enabled=False)
    with pytest.raises(ct.CopyError):
        ct.delete_follower(str(uuid4()), fid)


def test_rotated_key_replaces_old_key() -> None:
    uid = str(uuid4())
    created = ct.create_follower(uid, "A")
    new = ct.rotate_key(uid, created["follower"]["id"])
    with pytest.raises(PermissionError):
        ct.ea_poll(created["key"], _account())
    assert ct.ea_poll(new, _account())["trade_allowed"] is True


def test_lines_format_and_reports() -> None:
    uid = str(uuid4())
    key = ct.create_follower(uid, "A")["key"]
    ct.record_public_notices([_confirmed()])
    text = ct.render_lines(ct.ea_poll(key, _account()))
    head, sig, *_ = text.split("\n")
    assert head.split("|")[:3] == ["OK", "1", "OK"]
    parts = sig.split("|")
    assert (
        parts[0] == "S"
        and parts[3] == "BUY"
        and parts[4] == "2650.5"
        and parts[7] == "open"
    )
    sid = parts[1]
    saved = ct.ea_report(
        key, f"open|{sid}|ok|123|0.05|2650.6|BUY copied\nbogus line\nfly|x|ok\n"
    )
    assert saved == 1
    rows = ct.executions(uid)
    assert (
        rows[0]["action"] == "open"
        and rows[0]["lots"] == 0.05
        and rows[0]["side"] == "BUY"
    )


def test_follower_limit() -> None:
    uid = str(uuid4())
    for i in range(ct.MAX_FOLLOWERS_PER_USER):
        ct.create_follower(uid, f"A{i}")
    with pytest.raises(ct.CopyError):
        ct.create_follower(uid, "too many")


def _api(role: str) -> Any:
    from types import SimpleNamespace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app import main
    from app.domain.enums.user import UserRole
    from app.presentation.dependencies.auth import get_current_user
    from app.presentation.middleware.error_handler import register_exception_handlers
    from app.presentation.routers import copy_trading as router_mod

    router_mod._LAST_POLL.clear()
    app = FastAPI()
    register_exception_handlers(app)
    specs = tuple(s for s in main._ROUTER_SPECS if s[0] == "copy_trading")
    main._register_routers(app, SimpleNamespace(api_prefix="/api/v1"), specs=specs)
    user = SimpleNamespace(
        id=uuid4(),
        role=UserRole(role).value,
        email="u@example.invalid",
        display_name="u",
        status="active",
    )
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app, raise_server_exceptions=False)


def test_api_customer_flow_and_owner_only_control(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.domain.identity import designated_owner

    monkeypatch.setattr(designated_owner, "is_designated_owner_email", lambda _e: True)
    client = _api("trader")
    created = client.post("/api/v1/copy/followers", json={"label": "Demo"}).json()
    key = created["key"]
    first = client.get("/api/v1/copy/status").json()["followers"][0]
    assert (
        first["label"] == "Demo" and first["copy_state"]["reason"] == "UNKNOWN_ACCOUNT"
    )
    r = client.post(
        "/api/v1/copy/ea/poll?format=lines",
        content=b'{"login":"1","trade_mode":"demo","equity":1000}\x00',
        headers={"X-QF-Copy": key},
    )
    assert r.status_code == 200 and r.text.startswith("OK|1|OK|")
    again = client.post(
        "/api/v1/copy/ea/poll", content=b"{}", headers={"X-QF-Copy": key}
    )
    assert again.status_code == 429
    assert client.post("/api/v1/copy/ea/poll", content=b"{}").status_code == 401
    assert (
        client.post("/api/v1/copy/admin/control", json={"enabled": False}).status_code
        == 403
    )
    assert client.get("/api/v1/copy/ea").status_code == 200

    owner = _api("owner")
    bad = owner.post("/api/v1/copy/admin/control", json={"live_enabled": True})
    assert bad.status_code == 400
    ok = owner.post(
        "/api/v1/copy/admin/control",
        json={"live_enabled": True, "confirmation_phrase": PHRASE},
    )
    assert ok.status_code == 200 and ok.json()["control"]["live_enabled"] is True
    sig = owner.post(
        "/api/v1/copy/admin/test-signal",
        json={"side": "BUY", "entry": 2650, "sl": 2645, "tp": 2660},
    ).json()["signal"]
    assert (
        owner.post(f"/api/v1/copy/admin/signals/{sig['id']}/close").status_code == 200
    )
