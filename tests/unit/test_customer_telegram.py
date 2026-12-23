from datetime import UTC, datetime, timedelta

import pytest

from app.application.services import (
    customer_telegram as ct,
    trend_settings_store as tss,
)


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    ct.reset_for_tests()
    tss.reset_trend_settings_store_for_tests()
    monkeypatch.delenv("QF_CUSTOMER_TRADE_ALERTS", raising=False)
    yield
    ct.reset_for_tests()


def test_link_flow_one_time_code():
    code = ct.create_link_code("u1")
    assert ct.link_from_start(code, 4242)
    st = ct.status("u1")
    assert st["linked"] and st["alerts_enabled"]
    assert not ct.link_from_start(code, 4242)  # one time


def test_expired_code_rejected():
    now = datetime.now(UTC)
    code = ct.create_link_code("u2", now=now - timedelta(hours=1))
    assert not ct.link_from_start(code, 1, now=now)
    assert not ct.status("u2")["linked"]


def test_broadcast_off_by_default_and_paid_only(monkeypatch):
    sent = []
    monkeypatch.setattr(
        ct, "send_message", lambda chat, _text: sent.append(chat) or True
    )
    ct.link_from_start(ct.create_link_code("paid"), 11)
    ct.link_from_start(ct.create_link_code("free"), 22)
    monkeypatch.setattr(ct, "_has_paid_access", lambda uid: uid == "paid")
    assert ct.broadcast("x") == 0  # setting off by default
    monkeypatch.setenv("QF_CUSTOMER_TRADE_ALERTS", "on")
    assert ct.broadcast("x") == 1
    assert sent == [11]
    ct.set_enabled("paid", False)
    assert ct.broadcast("x") == 0


def test_start_handler_private_only(monkeypatch):
    from app.application.services.telegram_dispatcher import _handle_customer_start

    monkeypatch.setattr(ct, "send_message", lambda _chat, _text: True)
    code = ct.create_link_code("u3")
    group = {"chat": {"id": -5, "type": "group"}, "text": f"/start {code}"}
    assert _handle_customer_start(group) is False
    private = {"chat": {"id": 77, "type": "private"}, "text": f"/start {code}"}
    assert _handle_customer_start(private) is True
    assert ct.status("u3")["linked"]
