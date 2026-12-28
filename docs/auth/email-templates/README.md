# QuantForg emails

All emails are rendered by one design system in code:

- `app/application/services/email/layout.py`: QuantForg dark brand layout and blocks
- `app/application/services/email/catalog.py`: every template (auth, security,
  account, billing, trading, Academy, support), with sample data
- `app/application/services/email/sender.py`: Resend delivery, preferences,
  RFC 8058 one-click unsubscribe, delivery log (`email_messages`)
- `app/application/services/email/auth_hook.py`: Supabase **Send Email hook**

Preview and test-send every template in **Admin → Emails**.

## Auth emails (Supabase)

Best: switch on the Send Email hook so Supabase sends every auth email through
QuantForg:

1. Supabase → Authentication → Hooks → Send Email → HTTPS,
   URL `https://quantforg-production-a5773849.up.railway.app/api/v1/email/auth-hook`.
2. Generate the secret and set it on Railway as `SEND_EMAIL_HOOK_SECRET`.

Fallback (hook off): `supabase/templates/*.html` are rendered from the same
catalog by `scripts/render_supabase_auth_templates.py` and applied with
`scripts/apply_supabase_auth_email_templates.py` (needs `SUPABASE_ACCESS_TOKEN`).

The HTML files in this folder are the old design, kept for reference only.

Never promise trading profits. Use **Crypto Payment** in customer copy.
