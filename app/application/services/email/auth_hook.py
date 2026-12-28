"""Supabase Auth "Send Email" hook: render every auth email with our templates.

Supabase calls this HTTPS hook instead of its own mailer once the hook is
switched on (Dashboard → Authentication → Hooks). Requests are signed with the
Standard Webhooks scheme; the shared secret lives in SEND_EMAIL_HOOK_SECRET as
``v1,whsec_<base64>``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

from app.application.services.email import sender
from app.application.services.email.layout import SITE

TOLERANCE_S = 300

_SECURITY = {
    "password_changed_notification": "security_password_changed",
    "email_changed_notification": "security_email_changed",
    "phone_changed_notification": "security_phone_changed",
    "identity_linked_notification": "security_identity_linked",
    "identity_unlinked_notification": "security_identity_unlinked",
    "mfa_factor_enrolled_notification": "security_mfa_enrolled",
    "mfa_factor_unenrolled_notification": "security_mfa_unenrolled",
}


class HookError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def _secret_bytes() -> bytes | None:
    raw = os.environ.get("SEND_EMAIL_HOOK_SECRET", "").strip()
    if not raw:
        return None
    raw = raw.split(",", 1)[1] if raw.startswith("v1,") else raw
    raw = raw[len("whsec_") :] if raw.startswith("whsec_") else raw
    try:
        return base64.b64decode(raw)
    except ValueError:
        return None


def hook_configured() -> bool:
    return _secret_bytes() is not None


def verify(body: bytes, headers: dict[str, str], *, now: float | None = None) -> None:
    """Standard Webhooks signature check. Raises HookError when invalid."""
    key = _secret_bytes()
    if key is None:
        raise HookError(503, "Send email hook secret is not configured")
    msg_id = headers.get("webhook-id", "")
    ts = headers.get("webhook-timestamp", "")
    sigs = headers.get("webhook-signature", "")
    if not msg_id or not ts or not sigs:
        raise HookError(401, "Missing webhook signature headers")
    try:
        ts_int = int(ts)
    except ValueError as exc:
        raise HookError(401, "Bad webhook timestamp") from exc
    if abs((now or time.time()) - ts_int) > TOLERANCE_S:
        raise HookError(401, "Webhook timestamp outside tolerance")
    signed = f"{msg_id}.{ts}.".encode() + body
    expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()
    for part in sigs.split():
        version, _, sig = part.partition(",")
        if version == "v1" and hmac.compare_digest(sig, expected):
            return
    raise HookError(401, "Invalid webhook signature")


def _name(user: dict[str, Any]) -> str:
    meta = user.get("user_metadata") or {}
    for key in ("full_name", "name", "display_name", "first_name"):
        if str(meta.get(key) or "").strip():
            return str(meta[key]).strip()
    return ""


def _verify_url(token_hash: str, action: str, redirect_to: str) -> str:
    from core.config import get_settings

    base = (get_settings().supabase_url or "").rstrip("/")
    q = {"token": token_hash, "type": action}
    if redirect_to:
        q["redirect_to"] = redirect_to
    return f"{base}/auth/v1/verify?{urlencode(q)}"


def plan(payload: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    """Turn a hook payload into (template, recipient, context) sends."""
    user = payload.get("user") or {}
    data = payload.get("email_data") or {}
    action = str(data.get("email_action_type") or "")
    email = str(user.get("email") or "")
    new_email = str(user.get("new_email") or "")
    base: dict[str, Any] = {"email": email, "name": _name(user)}
    token = str(data.get("token") or "")
    token_hash = str(data.get("token_hash") or "")
    redirect_to = str(data.get("redirect_to") or "")

    if action == "signup":
        return [("auth_signup", email, {**base, "code": token})]
    if action == "recovery":
        url = f"{SITE}/reset-password?" + urlencode(
            {"token_hash": token_hash, "type": "recovery"}
        )
        return [("auth_recovery", email, {**base, "action_url": url})]
    if action == "magiclink":
        return [
            (
                "auth_magiclink",
                email,
                {
                    **base,
                    "code": token,
                    "action_url": _verify_url(token_hash, "magiclink", redirect_to),
                },
            )
        ]
    if action == "invite":
        return [
            (
                "auth_invite",
                email,
                {**base, "action_url": _verify_url(token_hash, "invite", redirect_to)},
            )
        ]
    if action == "email":
        return [("auth_email_otp", email, {**base, "code": token})]
    if action == "reauthentication":
        return [("auth_reauthentication", email, {**base, "code": token})]
    if action == "email_change":
        token_new = str(data.get("token_new") or "")
        token_hash_new = str(data.get("token_hash_new") or "")
        ctx = {**base, "new_email": new_email}
        if token and token_new:
            # Secure email change: Supabase reverses the hash names for
            # backward compatibility (current gets token_hash_new).
            return [
                (
                    "auth_email_change_current",
                    email,
                    {
                        **ctx,
                        "code": token,
                        "action_url": _verify_url(
                            token_hash_new, "email_change", redirect_to
                        ),
                    },
                ),
                (
                    "auth_email_change_new",
                    new_email,
                    {
                        **ctx,
                        "code": token_new,
                        "action_url": _verify_url(
                            token_hash, "email_change", redirect_to
                        ),
                    },
                ),
            ]
        return [
            (
                "auth_email_change_new",
                new_email or email,
                {
                    **ctx,
                    "code": token or token_new,
                    "action_url": _verify_url(token_hash, "email_change", redirect_to),
                },
            )
        ]
    if action in _SECURITY:
        ctx = {**base}
        if data.get("old_email"):
            ctx["old_email"] = data["old_email"]
        if data.get("provider"):
            ctx["provider"] = data["provider"]
            ctx["detail_label"] = "Method"
            ctx["detail"] = str(data["provider"]).title()
        if data.get("factor_type"):
            ctx["detail_label"] = "Method"
            ctx["detail"] = (
                "Authenticator app"
                if data["factor_type"] == "totp"
                else str(data["factor_type"])
            )
        sends = [(_SECURITY[action], email, ctx)]
        if action == "email_changed_notification" and data.get("old_email"):
            # Tell the old address too: that's where an attacker isn't.
            sends.append((_SECURITY[action], str(data["old_email"]), ctx))
        return sends
    raise HookError(400, f"Unsupported email action {action or '(none)'}")


async def handle(payload: dict[str, Any]) -> int:
    sends = plan(payload)
    user_id = str((payload.get("user") or {}).get("id") or "") or None
    delivered = 0
    for key, to, ctx in sends:
        if not to:
            continue
        result = await sender.send(key, to, ctx, user_id=user_id, timeout=4.0)
        if result.status == "failed" or (
            result.reason == "email_provider_not_configured"
            and not os.environ.get("PYTEST_CURRENT_TEST")
        ):
            raise HookError(500, "Email could not be sent")
        delivered += 1 if result.ok else 0
    return delivered
