#!/usr/bin/env python3
# ruff: noqa: E501
"""Render the Supabase Auth dashboard templates from the QuantForg email catalog.

These are the fallback used when the Send Email hook is off: same design, with
Supabase's Go template variables in place of real values. Writes to
supabase/templates/. Apply with scripts/apply_supabase_auth_email_templates.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.application.services.email.catalog import render_template  # noqa: E402

OUT = ROOT / "supabase" / "templates"

# file stem → (catalog key, context with Go template variables)
TEMPLATES: dict[str, tuple[str, dict[str, str]]] = {
    "confirmation": ("auth_signup", {"code": "{{ .Token }}", "email": ""}),
    "recovery": (
        "auth_recovery",
        {
            "email": "{{ .Email }}",
            "action_url": "{{ .SiteURL }}/reset-password?token_hash={{ .TokenHash }}&type=recovery",
        },
    ),
    "magic_link": (
        "auth_magiclink",
        {"action_url": "{{ .ConfirmationURL }}", "code": "{{ .Token }}"},
    ),
    "email_change": (
        "auth_email_change_new",
        {"new_email": "{{ .NewEmail }}", "action_url": "{{ .ConfirmationURL }}"},
    ),
    "invite": ("auth_invite", {"action_url": "{{ .ConfirmationURL }}"}),
    "reauthentication": ("auth_reauthentication", {"code": "{{ .Token }}"}),
    "password_changed_notification": (
        "security_password_changed",
        {"email": "{{ .Email }}", "time_text": "Just now"},
    ),
    "email_changed_notification": (
        "security_email_changed",
        {
            "email": "{{ .Email }}",
            "time_text": "Just now",
            "old_email": "{{ .OldEmail }}",
        },
    ),
    "identity_linked_notification": (
        "security_identity_linked",
        {
            "email": "{{ .Email }}",
            "time_text": "Just now",
            "provider": "{{ .Provider }}",
        },
    ),
    "identity_unlinked_notification": (
        "security_identity_unlinked",
        {
            "email": "{{ .Email }}",
            "time_text": "Just now",
            "provider": "{{ .Provider }}",
        },
    ),
    "mfa_factor_enrolled_notification": (
        "security_mfa_enrolled",
        {"email": "{{ .Email }}", "time_text": "Just now"},
    ),
    "mfa_factor_unenrolled_notification": (
        "security_mfa_unenrolled",
        {"email": "{{ .Email }}", "time_text": "Just now"},
    ),
}

SUBJECTS: dict[str, str] = {}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for stem, (key, ctx) in TEMPLATES.items():
        rendered = render_template(key, ctx)
        html = rendered.html
        (OUT / f"{stem}.html").write_text(html, encoding="utf-8")
        # Subjects stay free of Go variables (not every mailer renders them).
        SUBJECTS[stem] = rendered.subject.replace("{{ .Token }} is your", "Your")
        print(f"wrote {stem}.html  ({rendered.subject})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
