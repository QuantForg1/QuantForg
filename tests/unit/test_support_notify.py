import asyncio

from app.application.services import support_notify as sn


def test_last_message_and_snippet():
    t = {
        "messages": [
            {"role": "customer", "body": "a"},
            {"role": "staff", "body": "b  c"},
        ]
    }
    assert sn._last_message(t, "customer") == "a"
    assert sn._last_message(t, "staff") == "b  c"
    assert sn._snippet("x" * 300, 10) == "x" * 9 + "…"


def test_notify_is_silent_under_tests():
    sn.notify_owner({"id": "sup_1"}, "new")
    sn.notify_customer({"id": "sup_1", "user_id": "u"})


def test_customer_job_routes_reply(monkeypatch):
    sent = {}
    monkeypatch.setattr(
        sn, "_push", lambda uid, _t, _b, url: sent.setdefault("push", (uid, url))
    )
    monkeypatch.setattr(
        sn,
        "_telegram",
        lambda _uid, _text, require_alerts: sent.setdefault("tg", require_alerts),
    )
    monkeypatch.setattr(sn, "_user_email", lambda _uid: "c@example.com")

    async def fake_email(template, to, ctx, user_id=None):
        sent["email"] = (to, template, ctx["subject"])

    monkeypatch.setattr(sn, "_email", fake_email)
    ticket = {
        "id": "sup_9",
        "user_id": "u1",
        "subject": "Login",
        "messages": [{"role": "staff", "body": "Fixed"}],
    }
    asyncio.run(sn._customer_job(ticket))
    assert sent["push"] == ("u1", "/support?ticket=sup_9")
    assert sent["tg"] is True
    assert sent["email"] == ("c@example.com", "support_reply", "Login")
