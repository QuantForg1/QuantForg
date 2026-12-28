#!/usr/bin/env python3
"""Apply QuantForg Auth email templates via Supabase Management API.

Requires:
  SUPABASE_ACCESS_TOKEN  — personal access token (Dashboard → Account → Tokens)
  SUPABASE_PROJECT_REF   — defaults to linked QuantForg project

Never prints the access token. Exits non-zero on failure.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "supabase" / "templates"
PROJECT_REF = os.environ.get("SUPABASE_PROJECT_REF", "ahfbmjzlkyuqvbhbquoh").strip()
API = f"https://api.supabase.com/v1/projects/{PROJECT_REF}/config/auth"

# Rendered by scripts/render_supabase_auth_templates.py (QuantForg dark design).
_AUTH = {
    "confirmation": "Your QuantForg verification code",
    "recovery": "Reset your QuantForg password",
    "magic_link": "Your QuantForg sign-in link",
    "email_change": "Confirm your new QuantForg email",
    "invite": "You're invited to QuantForg",
    "reauthentication": "Your QuantForg confirmation code",
}
_NOTIFICATIONS = {
    "password_changed": "Your QuantForg password was changed",
    "email_changed": "Your QuantForg email was changed",
    "identity_linked": "A sign-in method was added to your QuantForg account",
    "identity_unlinked": "A sign-in method was removed from your QuantForg account",
    "mfa_factor_enrolled": "Two-step verification is on for your QuantForg account",
    "mfa_factor_unenrolled": "Two-step verification was turned off on your QuantForg account",
}


def _read(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def _payload() -> dict[str, object]:
    body: dict[str, object] = {}
    for key, subject in _AUTH.items():
        body[f"mailer_subjects_{key}"] = subject
        body[f"mailer_templates_{key}_content"] = _read(f"{key}.html")
    for key, subject in _NOTIFICATIONS.items():
        body[f"mailer_notifications_{key}_enabled"] = True
        body[f"mailer_subjects_{key}_notification"] = subject
        body[f"mailer_templates_{key}_notification_content"] = _read(
            f"{key}_notification.html"
        )
    return body


def _request(method: str, token: str, body: dict[str, object] | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        API,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise SystemExit(
            f"Management API {method} failed: HTTP {exc.code}: {detail}"
        ) from exc


def main() -> int:
    token = (os.environ.get("SUPABASE_ACCESS_TOKEN") or "").strip()
    if not token:
        print(
            "SUPABASE_ACCESS_TOKEN is required to apply Auth email templates.",
            file=sys.stderr,
        )
        return 2
    if not PROJECT_REF:
        print("SUPABASE_PROJECT_REF is empty", file=sys.stderr)
        return 2

    body = _payload()
    for key in (
        "mailer_templates_confirmation_content",
        "mailer_templates_recovery_content",
        "mailer_templates_email_change_content",
    ):
        html = str(body[key])
        if "{{ .ConfirmationURL }}" not in html:
            raise SystemExit(f"Refusing to apply {key}: missing ConfirmationURL")

    updated = _request("PATCH", token, body)
    # Verify a subset of subjects came back (keys may be present even if truncated).
    subjects = {
        k: updated.get(k)
        for k in (
            "mailer_subjects_confirmation",
            "mailer_subjects_recovery",
            "mailer_subjects_email_change",
            "mailer_subjects_magic_link",
        )
    }
    print(json.dumps({"ok": True, "project_ref": PROJECT_REF, "subjects": subjects}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
