from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import re
import time
from typing import Any

import pytest

from app.application.services.email import auth_hook, sender
from app.application.services.email.catalog import (
    CATEGORIES,
    TEMPLATES,
    catalog,
    render_template,
)

pytestmark = [pytest.mark.unit]

BANNED = ("guaranteed profit", "risk-free", "risk free", "get rich")


@pytest.fixture(autouse=True)
def _clean() -> Any:
    sender.reset_for_tests()
    yield
    sender.reset_for_tests()


@pytest.mark.parametrize("key", sorted(TEMPLATES))
def test_every_template_renders_clean_html_and_text(key: str) -> None:
    t = TEMPLATES[key]
    r = render_template(key, t.sample, unsubscribe_url="https://www.quantforg.com/u")
    assert r.subject and len(r.subject) <= 150 and "\n" not in r.subject
    assert r.preheader
    assert r.html.startswith("<!DOCTYPE html>") and "</html>" in r.html
    assert 'name="color-scheme" content="dark"' in r.html  # brand dark only
    assert "#061B35" in r.html  # QuantForg navy background
    assert "<" not in r.text and len(r.text) > 40
    low = (r.html + r.text).lower()
    for phrase in BANNED:
        assert phrase not in low, phrase
    # Every link is absolute https.
    for href in re.findall(r'href="([^"]+)"', r.html):
        assert href.startswith("https://"), href
    gated = CATEGORIES[t.category] is not None
    assert ("Unsubscribe from" in r.html) is gated


def test_catalog_lists_every_template() -> None:
    rows = catalog()
    assert len(rows) == len(TEMPLATES) >= 35
    assert {r["category"] for r in rows} >= {"auth", "security", "billing", "trading"}


def test_unsafe_values_are_escaped() -> None:
    r = render_template(
        "support_reply", {"subject": "<script>x</script>", "message": "<b>hi</b>"}
    )
    assert "<script>" not in r.html and "&lt;script&gt;" in r.html


def test_unsubscribe_tokens() -> None:
    tok = sender.unsubscribe_token("u1", "trading")
    assert sender.verify_token("u1", "trading", tok)
    assert not sender.verify_token("u1", "product", tok)
    assert not sender.verify_token("u2", "trading", tok)


def test_preferences_gate_optional_emails() -> None:
    assert sender.pref_enabled("u1", "trading") is True
    assert sender.pref_enabled("u1", "marketing") is False  # opt-in
    sender.set_pref("u1", "trading", False)
    res = asyncio.run(sender.send("trading_weekly_summary", "a@b.co", {}, user_id="u1"))
    assert res.status == "skipped" and res.reason == "user_opted_out"
    # Security emails ignore preferences.
    res = asyncio.run(
        sender.send("security_password_changed", "a@b.co", {}, user_id="u1")
    )
    assert res.reason == "email_provider_not_configured"


def test_invalid_recipient_and_unknown_template() -> None:
    assert (
        asyncio.run(sender.send("auth_signup", "nope", {})).reason
        == "invalid_recipient"
    )
    assert asyncio.run(sender.send("nope", "a@b.co", {})).reason == "unknown_template"


# ---------------------------------------------------------------- auth hook

SECRET = base64.b64encode(b"super-secret-hook-key-123456").decode()


def _signed(body: bytes, ts: int | None = None) -> dict[str, str]:
    ts = ts or int(time.time())
    msg_id = "msg_1"
    sig = base64.b64encode(
        hmac.new(
            base64.b64decode(SECRET), f"{msg_id}.{ts}.".encode() + body, hashlib.sha256
        ).digest()
    ).decode()
    return {
        "webhook-id": msg_id,
        "webhook-timestamp": str(ts),
        "webhook-signature": f"v1,{sig}",
    }


def test_hook_signature(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SEND_EMAIL_HOOK_SECRET", f"v1,whsec_{SECRET}")
    body = b'{"a":1}'
    auth_hook.verify(body, _signed(body))
    with pytest.raises(auth_hook.HookError):
        auth_hook.verify(body + b" ", _signed(body))
    with pytest.raises(auth_hook.HookError):
        auth_hook.verify(body, _signed(body, ts=int(time.time()) - 3600))
    monkeypatch.delenv("SEND_EMAIL_HOOK_SECRET")
    with pytest.raises(auth_hook.HookError) as exc:
        auth_hook.verify(body, _signed(body))
    assert exc.value.status == 503


def _payload(action: str, **data: Any) -> dict[str, Any]:
    return {
        "user": {
            "id": "11111111-1111-1111-1111-111111111111",
            "email": "amina@example.com",
            "new_email": "new@example.com",
            "user_metadata": {"full_name": "Amina K"},
        },
        "email_data": {
            "token": "123456",
            "token_hash": "hash_a",
            "redirect_to": "https://www.quantforg.com/dashboard",
            "email_action_type": action,
            "site_url": "https://www.quantforg.com",
            "token_new": "",
            "token_hash_new": "",
            **data,
        },
    }


def test_hook_plans_every_action() -> None:
    assert auth_hook.plan(_payload("signup"))[0][:2] == (
        "auth_signup",
        "amina@example.com",
    )
    rec = auth_hook.plan(_payload("recovery"))[0]
    assert rec[0] == "auth_recovery" and "token_hash=hash_a" in rec[2]["action_url"]
    assert rec[2]["action_url"].startswith("https://www.quantforg.com/reset-password")
    for action, key in (
        ("magiclink", "auth_magiclink"),
        ("invite", "auth_invite"),
        ("email", "auth_email_otp"),
        ("reauthentication", "auth_reauthentication"),
        ("password_changed_notification", "security_password_changed"),
        ("mfa_factor_enrolled_notification", "security_mfa_enrolled"),
        ("identity_linked_notification", "security_identity_linked"),
    ):
        assert auth_hook.plan(_payload(action))[0][0] == key
    # Secure email change: two emails with the reversed hash mapping.
    two = auth_hook.plan(
        _payload("email_change", token_new="654321", token_hash_new="hash_b")
    )
    assert [(k, to) for k, to, _ in two] == [
        ("auth_email_change_current", "amina@example.com"),
        ("auth_email_change_new", "new@example.com"),
    ]
    assert "token=hash_b" in two[0][2]["action_url"] and two[0][2]["code"] == "123456"
    assert "token=hash_a" in two[1][2]["action_url"] and two[1][2]["code"] == "654321"
    changed = auth_hook.plan(
        _payload("email_changed_notification", old_email="old@example.com")
    )
    assert {to for _, to, _ in changed} == {"amina@example.com", "old@example.com"}
    with pytest.raises(auth_hook.HookError):
        auth_hook.plan(_payload("unknown_kind"))


def test_hook_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app import main

    monkeypatch.setenv("SEND_EMAIL_HOOK_SECRET", f"v1,whsec_{SECRET}")
    app = FastAPI()
    specs = tuple(s for s in main._ROUTER_SPECS if s[0] == "email")
    main._register_routers(app, SimpleNamespace(api_prefix="/api/v1"), specs=specs)
    client = TestClient(app)
    body = json.dumps(_payload("signup")).encode()
    ok = client.post("/api/v1/email/auth-hook", content=body, headers=_signed(body))
    assert ok.status_code == 200 and ok.json() == {}
    bad = client.post("/api/v1/email/auth-hook", content=body, headers={})
    assert bad.status_code == 401
    # One-click unsubscribe works without login and rejects forged tokens.
    q = sender.unsubscribe_query("u9", "trading")
    assert client.post(f"/api/v1/email/unsubscribe/one-click?{q}").status_code == 200
    assert sender.pref_enabled("u9", "trading") is False
    forged = client.post("/api/v1/email/unsubscribe/one-click?u=u9&c=trading&t=x")
    assert forged.status_code == 400
