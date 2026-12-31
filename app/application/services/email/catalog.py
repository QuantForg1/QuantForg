# ruff: noqa: ARG005, E501
"""Every QuantForg email, in one place.

Each template has a key, a category (which decides whether the user's email
preferences apply), a subject, a preheader and its content blocks. ``sample``
holds realistic example data for previews and tests.

Copy rules: plain words, one clear action, say what happened and what to do
next, never promise profit, and tell people what to do if it wasn't them.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

from app.application.services.email.layout import (
    SITE,
    Block,
    Button,
    Callout,
    Code,
    Details,
    Divider,
    Footer,
    Heading,
    Paragraph,
    Quote,
    Steps,
    render,
)

Ctx = dict[str, Any]

# Category → user preference that can switch it off (None = always sent,
# because the user needs it: sign-in, security, billing, support answers).
CATEGORIES: dict[str, str | None] = {
    "auth": None,
    "security": None,
    "billing": None,
    "account": None,
    "support": None,
    "internal": None,
    "trading": "trading",
    "learning": "product",
    "product": "product",
    "marketing": "marketing",
}
CATEGORY_LABELS = {
    "auth": "Sign-in and verification",
    "security": "Security alerts",
    "billing": "Billing and receipts",
    "account": "Account",
    "support": "Support",
    "internal": "Owner alerts",
    "trading": "Trading updates",
    "learning": "Academy",
    "product": "Product updates",
    "marketing": "News and offers",
}


@dataclass
class Template:
    key: str
    category: str
    name: str
    description: str
    subject: Callable[[Ctx], str]
    preheader: Callable[[Ctx], str]
    blocks: Callable[[Ctx], list[Block]]
    sample: Ctx = field(default_factory=dict)
    risk_note: bool = False


TEMPLATES: dict[str, Template] = {}


def _register(t: Template) -> Template:
    if t.key in TEMPLATES:
        raise ValueError(f"duplicate email template {t.key}")
    if t.category not in CATEGORIES:
        raise ValueError(f"unknown category {t.category}")
    TEMPLATES[t.key] = t
    return t


# ---------------------------------------------------------------- helpers


def _s(ctx: Ctx, key: str, default: str = "") -> str:
    value = ctx.get(key)
    return default if value is None or str(value).strip() == "" else str(value).strip()


def _hello(ctx: Ctx) -> str:
    name = _s(ctx, "name").split(" ")[0] if _s(ctx, "name") else ""
    return f"Hi {name}," if name else "Hi there,"


def _money(value: Any, currency: str = "USD") -> str:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return str(value or "")
    return (
        f"${amount:,.2f} {currency}"
        if currency == "USD"
        else f"{amount:,.2f} {currency}"
    )


def _date(value: Any) -> str:
    if not value:
        return ""
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return str(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


def _day(value: Any) -> str:
    text = _date(value)
    return text.split(",")[0] if text else ""


def _now(ctx: Ctx) -> str:
    if _s(ctx, "time_text"):
        return _s(ctx, "time_text")
    return _date(ctx.get("time") or datetime.now(UTC))


def _url(ctx: Ctx, key: str, path: str) -> str:
    return _s(ctx, key) or f"{SITE}{path}"


SECURE_URL = f"{SITE}/forgot-password"
SUPPORT_URL = f"{SITE}/support"

# ---------------------------------------------------------------- auth


def _signup_blocks(ctx: Ctx) -> list[Block]:
    email = _s(ctx, "email")
    verify = f"{SITE}/verify-email" + (f"?email={quote(email)}" if email else "")
    return [
        Heading("Confirm your email"),
        Paragraph(
            "Welcome to QuantForg. Enter this code on the verification page to "
            "finish creating your account."
        ),
        Code(_s(ctx, "code", "000000"), "The code expires in 60 minutes."),
        Button("Open the verification page", verify),
        Paragraph(
            "Never share this code. QuantForg will never ask you for it by phone, "
            "chat or email.",
            small=True,
        ),
        Paragraph(
            "Didn't sign up? You can ignore this email. No account is created "
            "without the code.",
            small=True,
        ),
    ]


_register(
    Template(
        key="auth_signup",
        category="auth",
        name="Verify email (sign-up)",
        description="Six-digit code sent when someone creates an account.",
        subject=lambda c: (
            f"{_s(c, 'code', '000000')} is your QuantForg verification code"
        ),
        preheader=lambda c: (
            "Enter it to finish creating your account. It expires in 60 minutes."
        ),
        blocks=_signup_blocks,
        sample={"email": "amina@example.com", "code": "482913"},
    )
)

_register(
    Template(
        key="auth_email_otp",
        category="auth",
        name="Sign-in code",
        description="One-time code to sign in without a password.",
        subject=lambda c: f"{_s(c, 'code', '000000')} is your QuantForg sign-in code",
        preheader=lambda c: "Use it to sign in. It expires in 60 minutes.",
        blocks=lambda c: [
            Heading("Your sign-in code"),
            Paragraph("Enter this code to sign in to QuantForg."),
            Code(_s(c, "code", "000000"), "The code expires in 60 minutes."),
            Paragraph(
                "If you didn't try to sign in, you can ignore this email. Your "
                "account stays safe.",
                small=True,
            ),
        ],
        sample={"code": "730214"},
    )
)

_register(
    Template(
        key="auth_magiclink",
        category="auth",
        name="Sign-in link",
        description="Passwordless sign-in link.",
        subject=lambda c: "Your QuantForg sign-in link",
        preheader=lambda c: "Tap to sign in. The link works once and expires soon.",
        blocks=lambda c: [
            Heading("Sign in to QuantForg"),
            Paragraph(
                "Tap the button to sign in. The link works once and expires in 60 minutes."
            ),
            Button("Sign in", _s(c, "action_url", SITE), fallback_link=True),
            *(
                [Paragraph("Or enter this code:"), Code(_s(c, "code"))]
                if _s(c, "code")
                else []
            ),
            Paragraph(
                "If you didn't ask to sign in, you can ignore this email.", small=True
            ),
        ],
        sample={"action_url": f"{SITE}/login", "code": "551908"},
    )
)

_register(
    Template(
        key="auth_recovery",
        category="auth",
        name="Reset password",
        description="Password reset link.",
        subject=lambda c: "Reset your QuantForg password",
        preheader=lambda c: "Choose a new password. The link expires in 60 minutes.",
        blocks=lambda c: [
            Heading("Reset your password"),
            Paragraph(
                f"{_hello(c)} we received a request to reset the password for "
                f"**{_s(c, 'email', 'your account')}**."
            ),
            Button(
                "Choose a new password",
                _s(c, "action_url", SECURE_URL),
                fallback_link=True,
            ),
            Paragraph("The link works once and expires in 60 minutes.", small=True),
            Callout(
                "If you didn't ask for this, you can ignore this email. Your password "
                "stays the same. If you get these emails often, contact support.",
                tone="info",
                title="Not you?",
            ),
        ],
        sample={
            "email": "amina@example.com",
            "name": "Amina",
            "action_url": f"{SITE}/reset-password",
        },
    )
)

_register(
    Template(
        key="auth_email_change_current",
        category="auth",
        name="Confirm email change (current address)",
        description="Sent to the current address when the account email is changed.",
        subject=lambda c: "Confirm your QuantForg email change",
        preheader=lambda c: (
            f"Change your sign-in email to {_s(c, 'new_email', 'a new address')}."
        ),
        blocks=lambda c: [
            Heading("Confirm your email change"),
            Paragraph(
                f"Someone asked to change the email on your QuantForg account from "
                f"**{_s(c, 'email')}** to **{_s(c, 'new_email')}**."
            ),
            Button("Confirm the change", _s(c, "action_url", SITE), fallback_link=True),
            *(
                [Paragraph("Or enter this code:"), Code(_s(c, "code"))]
                if _s(c, "code")
                else []
            ),
            Callout(
                "Don't confirm. Reset your password now and contact support, so we "
                "can protect your account.",
                tone="danger",
                title="Wasn't you?",
            ),
        ],
        sample={
            "email": "amina@example.com",
            "new_email": "amina.k@example.org",
            "action_url": SITE,
        },
    )
)

_register(
    Template(
        key="auth_email_change_new",
        category="auth",
        name="Confirm email change (new address)",
        description="Sent to the new address to prove it belongs to the user.",
        subject=lambda c: "Confirm your new QuantForg email",
        preheader=lambda c: "One tap to start using this address for QuantForg.",
        blocks=lambda c: [
            Heading("Confirm your new email"),
            Paragraph(
                f"Confirm **{_s(c, 'new_email', _s(c, 'email'))}** as the email for "
                "your QuantForg account."
            ),
            Button("Confirm this email", _s(c, "action_url", SITE), fallback_link=True),
            *(
                [Paragraph("Or enter this code:"), Code(_s(c, "code"))]
                if _s(c, "code")
                else []
            ),
            Paragraph(
                "If you didn't ask for this, ignore this email. Nothing changes.",
                small=True,
            ),
        ],
        sample={"new_email": "amina.k@example.org", "action_url": SITE},
    )
)

_register(
    Template(
        key="auth_invite",
        category="auth",
        name="Invitation",
        description="Invite someone to create a QuantForg account.",
        subject=lambda c: "You're invited to QuantForg",
        preheader=lambda c: "Accept the invitation to set up your account.",
        blocks=lambda c: [
            Heading("You're invited to QuantForg"),
            Paragraph(
                "You've been invited to QuantForg: automated gold trading on your own "
                "MT5 account, with free forex courses and trading tools."
            ),
            Button(
                "Accept the invitation", _s(c, "action_url", SITE), fallback_link=True
            ),
            Paragraph(
                "If you weren't expecting this, you can ignore this email.", small=True
            ),
        ],
        sample={"action_url": SITE},
    )
)

_register(
    Template(
        key="auth_reauthentication",
        category="auth",
        name="Confirm a sensitive action",
        description="Code to confirm it's really you before a sensitive change.",
        subject=lambda c: (
            f"{_s(c, 'code', '000000')} is your QuantForg confirmation code"
        ),
        preheader=lambda c: "Confirm it's you before this change goes through.",
        blocks=lambda c: [
            Heading("Confirm it's you"),
            Paragraph("Enter this code to confirm a change to your account."),
            Code(_s(c, "code", "000000"), "The code expires in 60 minutes."),
            Callout(
                "Don't share the code. Reset your password and contact support.",
                tone="danger",
                title="Didn't start this?",
            ),
        ],
        sample={"code": "908112"},
    )
)

# ---------------------------------------------------------------- security


def _security(
    key: str,
    name: str,
    subject: str,
    heading: str,
    line: Callable[[Ctx], str],
    *,
    good: bool = False,
    sample: Ctx | None = None,
) -> None:
    def blocks(c: Ctx) -> list[Block]:
        rows = [("Account", _s(c, "email", "your account")), ("When", _now(c))]
        if _s(c, "detail"):
            rows.insert(1, (_s(c, "detail_label", "Detail"), _s(c, "detail")))
        out: list[Block] = [
            Heading(heading),
            Paragraph(f"{_hello(c)} {line(c)}"),
            Details(rows),
        ]
        if good:
            out.append(
                Paragraph(
                    "No action is needed. If this wasn't you, secure your account now.",
                    small=True,
                )
            )
            out.append(Button("Review security", f"{SITE}/settings"))
        else:
            out.append(
                Callout(
                    "Reset your password now and review your sign-in methods. Then "
                    "contact support so we can help.",
                    tone="danger",
                    title="Wasn't you?",
                )
            )
            out.append(Button("Secure my account", SECURE_URL))
        return out

    _register(
        Template(
            key=key,
            category="security",
            name=name,
            description=f"Security alert: {name.lower()}.",
            subject=lambda c: subject,
            preheader=lambda c: f"{heading}. If this wasn't you, act now.",
            blocks=blocks,
            sample={"email": "amina@example.com", "name": "Amina", **(sample or {})},
        )
    )


_security(
    "security_password_changed",
    "Password changed",
    "Your QuantForg password was changed",
    "Your password was changed",
    lambda c: "the password for your QuantForg account was just changed.",
)
_security(
    "security_email_changed",
    "Email changed",
    "Your QuantForg email was changed",
    "Your email was changed",
    lambda c: (
        f"your QuantForg sign-in email changed from {_s(c, 'old_email', 'this address')} "
        f"to {_s(c, 'email')}."
    ),
    sample={"old_email": "amina@example.com", "email": "amina.k@example.org"},
)
_security(
    "security_phone_changed",
    "Phone changed",
    "Your QuantForg phone number was changed",
    "Your phone number was changed",
    lambda c: "the phone number on your QuantForg account was just changed.",
)
_security(
    "security_identity_linked",
    "Sign-in method added",
    "A sign-in method was added to your QuantForg account",
    "A sign-in method was added",
    lambda c: (
        f"{_s(c, 'provider', 'a new sign-in method').title()} can now be used to sign in to your account."
    ),
    sample={"provider": "google", "detail_label": "Method", "detail": "Google"},
)
_security(
    "security_identity_unlinked",
    "Sign-in method removed",
    "A sign-in method was removed from your QuantForg account",
    "A sign-in method was removed",
    lambda c: (
        f"{_s(c, 'provider', 'a sign-in method').title()} can no longer be used to sign in to your account."
    ),
    sample={"provider": "google", "detail_label": "Method", "detail": "Google"},
)
_security(
    "security_mfa_enrolled",
    "Two-step verification on",
    "Two-step verification is on for your QuantForg account",
    "Two-step verification is on",
    lambda c: (
        "your account now asks for a code from your authenticator app when you sign in."
    ),
    good=True,
)
_security(
    "security_mfa_unenrolled",
    "Two-step verification off",
    "Two-step verification was turned off on your QuantForg account",
    "Two-step verification was turned off",
    lambda c: "your account no longer asks for an authenticator code when you sign in.",
)

_register(
    Template(
        key="security_copy_live_confirmed",
        category="security",
        name="Real-money copy trading confirmed",
        description="Sent when a customer allows copy trading on a real-money account.",
        subject=lambda c: "Real-money copy trading is on for your MT5 account",
        preheader=lambda c: (
            "New robot trades will be copied with real money on this account."
        ),
        blocks=lambda c: [
            Heading("Real-money copying is on"),
            Paragraph(
                f"{_hello(c)} you confirmed copy trading on a real-money account. "
                "When the QuantForg robot opens a gold trade, the Copy EA on this "
                "account will open one too, sized from your risk settings."
            ),
            Details(
                [
                    ("Account", _s(c, "account", "MT5 account")),
                    ("Risk per trade", f"{_s(c, 'risk_pct', '1')}% of equity"),
                    ("Daily loss limit", f"{_s(c, 'daily_loss_pct', '5')}%"),
                    ("Confirmed", _now(c)),
                ]
            ),
            Callout(
                "Copied trades can lose money. You can pause copying or switch real "
                "money off at any time on the Copy trading page.",
                tone="warning",
                title="Trading risk",
            ),
            Button("Manage copy trading", f"{SITE}/copy-trading"),
            Paragraph(
                "Wasn't you? Turn real money off now and reset your password.",
                small=True,
            ),
        ],
        sample={
            "name": "Amina",
            "account": "IC Markets real · 5123001",
            "risk_pct": "1",
            "daily_loss_pct": "5",
        },
        risk_note=True,
    )
)

# ---------------------------------------------------------------- account

_register(
    Template(
        key="account_welcome",
        category="account",
        name="Welcome",
        description="Sent once the email is verified.",
        subject=lambda c: "Welcome to QuantForg",
        preheader=lambda c: "Your account is ready. Here is how to get started.",
        blocks=lambda c: [
            Heading("Welcome to QuantForg"),
            Paragraph(
                f"{_hello(c)} your account is ready. QuantForg trades gold (XAUUSD) "
                "on your own MT5 account, inside the risk limits you set. Here is "
                "how to get started:"
            ),
            Steps(
                [
                    "Pick your goal on the dashboard to see your first steps.",
                    "Connect an MT5 demo account and try the robot free for 3 days.",
                    "Set your risk per trade and daily loss limit.",
                    "Learn the basics free in the QuantForg Academy, with certificates.",
                    "Choose a plan when you are ready to trade a live account.",
                ]
            ),
            Button("Open your dashboard", f"{SITE}/dashboard"),
            Divider(),
            Paragraph(
                "Questions? Reply through the help centre and a person from our team "
                "will answer.",
                small=True,
            ),
        ],
        sample={"name": "Amina"},
        risk_note=True,
    )
)

# ---------------------------------------------------------------- billing


def _order_rows(c: Ctx) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if _s(c, "plan_name"):
        rows.append(("Plan", _s(c, "plan_name")))
    if c.get("amount_usd") not in (None, ""):
        rows.append(("Amount", _money(c.get("amount_usd"))))
    if _s(c, "order_code"):
        rows.append(("Reference", _s(c, "order_code")))
    if _s(c, "pay_currency"):
        rows.append(("Paid with", _s(c, "pay_currency").upper()))
    if _s(c, "period_end"):
        rows.append(("Access until", _day(c.get("period_end"))))
    return rows


def _billing(
    key: str,
    name: str,
    subject: Callable[[Ctx], str],
    heading: str,
    intro: Callable[[Ctx], str],
    *,
    cta: tuple[str, str] = ("Open billing", "/billing"),
    tone: str | None = None,
    note: str = "",
    preheader: str = "",
    sample: Ctx | None = None,
) -> None:
    def blocks(c: Ctx) -> list[Block]:
        out: list[Block] = [Heading(heading), Paragraph(f"{_hello(c)} {intro(c)}")]
        rows = _order_rows(c)
        if rows:
            out.append(Details(rows, title="Details"))
        if _s(c, "summary") and not rows:
            out.append(Paragraph(_s(c, "summary")))
        if note:
            out.append(Callout(note, tone=tone or "info"))  # type: ignore[arg-type]
        out.append(Button(cta[0], _url(c, "cta_url", cta[1])))
        out.append(
            Paragraph(
                "Questions about a payment? Contact support with the reference above.",
                small=True,
            )
        )
        return out

    _register(
        Template(
            key=key,
            category="billing",
            name=name,
            description=f"Billing: {name.lower()}.",
            subject=lambda c: _s(c, "_subject") or subject(c),
            preheader=lambda c: preheader or heading,
            blocks=blocks,
            sample={
                "name": "Amina",
                "plan_name": "Professional",
                "amount_usd": 99,
                "order_code": "QF-8K2D-7HQA",
                **(sample or {}),
            },
        )
    )


def _plan(c: Ctx) -> str:
    return _s(c, "plan_name", "QuantForg")


_billing(
    "billing_invoice_created",
    "Invoice ready",
    lambda c: f"Your QuantForg invoice for {_plan(c)} is ready",
    "Your invoice is ready",
    lambda c: (
        f"here is your invoice for the {_plan(c)} plan. Pay it with crypto to start or continue your plan."
    ),
    cta=("Pay invoice", "/billing"),
    note="Crypto invoices expire if they are not paid. If yours expires, create a new one from Billing.",
    preheader="Pay with crypto to start or continue your plan.",
    sample={"cta_url": f"{SITE}/billing"},
)
_billing(
    "billing_payment_pending",
    "Payment being confirmed",
    lambda c: "We're confirming your QuantForg payment",
    "We're confirming your payment",
    lambda c: (
        "we've seen your crypto payment and are waiting for the network to confirm it. This usually takes a few minutes."
    ),
    note="No action is needed. We'll email you as soon as it's confirmed.",
    preheader="Crypto confirmations usually take a few minutes.",
)
_billing(
    "billing_payment_confirmed",
    "Payment received",
    lambda c: "Payment received: thank you",
    "Payment received",
    lambda c: "thank you. Your payment is confirmed. Keep this email as your receipt.",
    cta=("View receipts", "/billing"),
    preheader="Your QuantForg payment is confirmed. This is your receipt.",
    sample={"pay_currency": "usdttrc20", "period_end": "2027-01-28T00:00:00Z"},
)
_billing(
    "billing_payment_failed",
    "Payment didn't go through",
    lambda c: "Your QuantForg payment didn't go through",
    "Your payment didn't go through",
    lambda c: (
        "your crypto payment didn't complete, so no plan change was made. You can try again from Billing."
    ),
    cta=("Try again", "/billing"),
    tone="warning",
    note="If funds left your wallet but the payment shows as failed, contact support with the reference. We'll check it for you.",
    preheader="No change was made. You can try again from Billing.",
)
_billing(
    "billing_payment_expired",
    "Invoice expired",
    lambda c: "Your QuantForg invoice expired",
    "Your invoice expired",
    lambda c: (
        "the invoice expired before a payment arrived. Create a new invoice when you're ready."
    ),
    cta=("Create a new invoice", "/pricing"),
    preheader="Create a new invoice when you're ready.",
)
_billing(
    "billing_subscription_activated",
    "Plan active",
    lambda c: f"Your {_plan(c)} plan is active",
    "Your plan is active",
    lambda c: (
        f"your {_plan(c)} plan is active. Connect your MT5 account and set your "
        "risk, and the robot can start trading for you."
    ),
    cta=("Connect your MT5 account", "/broker"),
    preheader="Connect MT5 and set your risk to get started.",
    sample={"period_end": "2027-01-28T00:00:00Z"},
)
_billing(
    "billing_subscription_upgraded",
    "Plan upgraded",
    lambda c: f"You're now on {_plan(c)}",
    "Your plan was upgraded",
    lambda c: f"you're now on the {_plan(c)} plan. The new limits apply right away.",
    preheader="Your new plan limits apply right away.",
)
_billing(
    "billing_subscription_downgraded",
    "Plan changed",
    lambda c: f"Your QuantForg plan changed to {_plan(c)}",
    "Your plan changed",
    lambda c: (
        f"your plan is now {_plan(c)}. Check that your connected accounts fit the new limits."
    ),
    preheader="Check your accounts fit the new limits.",
)
_billing(
    "billing_renewal_reminder",
    "Renewal reminder",
    lambda c: "Your QuantForg plan ends soon",
    "Your plan ends soon",
    lambda c: (
        _s(c, "summary")
        or "your plan period ends soon. Pay a new invoice before then to keep the robot running."
    ),
    cta=("Renew now", "/billing"),
    note="Crypto plans don't renew automatically. Pay a new invoice to continue.",
    preheader="Renew to keep the robot running without a break.",
    sample={"period_end": "2027-01-28T00:00:00Z"},
)
_billing(
    "billing_subscription_past_due",
    "Payment overdue",
    lambda c: "Your QuantForg payment is overdue",
    "Your payment is overdue",
    lambda c: (
        _s(c, "summary")
        or "your plan period ended and you're now in the grace period. Renew to avoid an interruption."
    ),
    cta=("Renew now", "/billing"),
    tone="warning",
    note="The robot stops trading for your account when the grace period ends.",
    preheader="Renew now to keep automated trading on.",
)
_billing(
    "billing_subscription_expired",
    "Plan expired",
    lambda c: "Your QuantForg plan has expired",
    "Your plan has expired",
    lambda c: (
        "your plan has ended, so the robot has stopped trading for your account. Your data and settings are kept."
    ),
    cta=("Choose a plan", "/pricing"),
    preheader="Your settings are kept. Renew any time to continue.",
)
_billing(
    "billing_subscription_cancelled",
    "Plan cancelled",
    lambda c: "Your QuantForg plan was cancelled",
    "Your plan was cancelled",
    lambda c: (
        "your plan was cancelled. You keep access until the end of the period you paid for."
    ),
    cta=("Open billing", "/billing"),
    preheader="You keep access until the end of your paid period.",
    sample={"period_end": "2027-01-28T00:00:00Z"},
)
_billing(
    "billing_trial_activated",
    "Trial started",
    lambda c: "Your QuantForg trial has started",
    "Your trial has started",
    lambda c: (
        _s(c, "summary")
        or "your trial is active. Connect a demo MT5 account to see the robot work."
    ),
    cta=("Connect your MT5 account", "/broker"),
    preheader="Connect a demo account to see the robot work.",
)
_billing(
    "billing_trial_expiring",
    "Trial ending",
    lambda c: "Your QuantForg trial ends soon",
    "Your trial ends soon",
    lambda c: (
        _s(c, "summary")
        or "your trial ends within 48 hours. Choose a plan to keep the robot running."
    ),
    cta=("Choose a plan", "/pricing"),
    preheader="Choose a plan to keep going.",
)
_billing(
    "billing_trial_expired",
    "Trial ended",
    lambda c: "Your QuantForg trial has ended",
    "Your trial has ended",
    lambda c: (
        _s(c, "summary")
        or "your trial has ended. Choose a plan to switch the robot back on."
    ),
    cta=("Choose a plan", "/pricing"),
    preheader="Choose a plan to switch the robot back on.",
)

# ---------------------------------------------------------------- trading


def _weekly_blocks(c: Ctx) -> list[Block]:
    trades = int(c.get("trades") or 0)
    out: list[Block] = [Heading("Your QuantForg week")]
    if trades:
        wins = int(c.get("wins") or 0)
        rows = [
            ("Trades closed", str(trades)),
            ("Won", str(wins)),
            ("Did not win", str(trades - wins)),
        ]
        if c.get("net_pnl_usd") is not None:
            rows.append(("Net on the reference account", _money(c.get("net_pnl_usd"))))
        out.append(
            Paragraph(f"{_hello(c)} here is how the robot traded gold this week:")
        )
        out.append(Details(rows, title=_s(c, "week_label", "This week")))
    else:
        out.append(
            Paragraph(
                f"{_hello(c)} the robot opened no trades this week. It waits until market "
                "conditions and your risk limits allow a trade, so quiet weeks are normal."
            )
        )
    out.append(Button("Open your dashboard", f"{SITE}/dashboard"))
    out.append(
        Paragraph(
            "Numbers come from QuantForg's public reference account. Your own "
            "results depend on your broker, account size and risk settings.",
            small=True,
        )
    )
    return out


_register(
    Template(
        key="trading_weekly_summary",
        category="trading",
        name="Weekly summary",
        description="Monday summary of the robot's week.",
        subject=lambda c: f"Your QuantForg week ({_s(c, 'week_label', 'this week')})",
        preheader=lambda c: "How the robot traded gold this week.",
        blocks=_weekly_blocks,
        sample={
            "name": "Amina",
            "trades": 6,
            "wins": 4,
            "net_pnl_usd": 38.4,
            "week_label": "22 to 28 Dec",
        },
        risk_note=True,
    )
)

_register(
    Template(
        key="trading_copy_connected",
        category="trading",
        name="Copy EA connected",
        description="First time a Copy EA connects for an account.",
        subject=lambda c: "Your MT5 account is connected to copy trading",
        preheader=lambda c: (
            "The Copy EA is online and waiting for the robot's next trade."
        ),
        blocks=lambda c: [
            Heading("Copy trading is connected"),
            Paragraph(
                f"{_hello(c)} the QuantForg Copy EA is online on your MT5 account. "
                "It will copy the robot's next gold trade, sized from your risk settings."
            ),
            Details(
                [
                    ("Account", _s(c, "account", "MT5 account")),
                    ("Login", _s(c, "login", "—")),
                    ("Server", _s(c, "server", "—")),
                    ("Type", "Real money" if _s(c, "trade_mode") == "real" else "Demo"),
                ]
            ),
            *(
                [
                    Callout(
                        "Real-money accounts copy only after you confirm real money on "
                        "the Copy trading page.",
                        tone="info",
                    )
                ]
                if _s(c, "trade_mode") == "real"
                else []
            ),
            Paragraph(
                "Keep MT5 running with Algo Trading on. A VPS keeps it online when your computer sleeps.",
                small=True,
            ),
            Button("Manage copy trading", f"{SITE}/copy-trading"),
        ],
        sample={
            "name": "Amina",
            "account": "Exness demo",
            "login": "81234567",
            "server": "Exness-MT5Trial8",
            "trade_mode": "demo",
        },
        risk_note=True,
    )
)

# ---------------------------------------------------------------- learning

_register(
    Template(
        key="learning_certificate",
        category="learning",
        name="Certificate earned",
        description="Sent when a learner completes a course.",
        subject=lambda c: (
            f"You earned your certificate: {_s(c, 'course', 'QuantForg course')}"
        ),
        preheader=lambda c: "Congratulations. Share it on LinkedIn or keep learning.",
        blocks=lambda c: [
            Heading("You earned your certificate"),
            Paragraph(
                f"{_hello(c)} congratulations on completing **{_s(c, 'course', 'your course')}**. "
                "Your certificate is ready to view, download and share."
            ),
            Details(
                [
                    ("Course", _s(c, "course", "—")),
                    ("Certificate ID", _s(c, "code", "—")),
                    ("Issued", _day(c.get("issued_at")) or _day(datetime.now(UTC))),
                ]
            ),
            Button("View your certificate", _url(c, "certificate_url", "/courses")),
            Paragraph(
                "Anyone can check it at the public link, so it's easy to add to "
                "LinkedIn or your CV.",
                small=True,
            ),
            *(
                [Paragraph(f"Next up: **{_s(c, 'next_course')}**.")]
                if _s(c, "next_course")
                else []
            ),
        ],
        sample={
            "name": "Amina",
            "course": "Risk Management",
            "code": "QF-7K2M-9XQA-4D1P",
            "certificate_url": f"{SITE}/certificates/QF-7K2M-9XQA-4D1P",
            "next_course": "Technical Analysis",
        },
    )
)

# ---------------------------------------------------------------- support

_register(
    Template(
        key="support_reply",
        category="support",
        name="Support answered",
        description="Our team replied to a customer's support request.",
        subject=lambda c: f"Re: {_s(c, 'subject', 'your support request')}",
        preheader=lambda c: "We answered your request. Reply in QuantForg to continue.",
        blocks=lambda c: [
            Heading("We answered your request"),
            Paragraph(
                f"{_hello(c)} here is our reply to **{_s(c, 'subject', 'your request')}**:"
            ),
            Quote(_s(c, "message", "…"), _s(c, "author", "QuantForg support")),
            Button("Reply in QuantForg", _url(c, "ticket_url", "/support")),
            Paragraph(
                "Please reply in QuantForg so the whole conversation stays together.",
                small=True,
            ),
        ],
        sample={
            "name": "Amina",
            "subject": "Connecting my Exness account",
            "message": "Thanks for writing. Use your MT5 investor password to link the account, and pick the server shown in MT5 under File → Login.",
            "ticket_url": f"{SITE}/support",
        },
    )
)

_register(
    Template(
        key="support_owner_alert",
        category="internal",
        name="Owner: support activity",
        description="Tells the owner about new tickets and replies.",
        subject=lambda c: (
            f"{_s(c, 'kind_title', 'Support')}: {_s(c, 'subject', 'ticket')}"
        ),
        preheader=lambda c: f"From {_s(c, 'customer', 'a customer')}.",
        blocks=lambda c: [
            Heading(_s(c, "kind_title", "Support activity")),
            Details(
                [
                    ("Customer", _s(c, "customer", "—")),
                    ("Subject", _s(c, "subject", "—")),
                ]
            ),
            Quote(_s(c, "message", "…")),
            Button("Open the ticket", _url(c, "ticket_url", "/admin/support")),
        ],
        sample={
            "kind_title": "New support ticket",
            "customer": "amina@example.com",
            "subject": "Connecting my Exness account",
            "message": "Hi, which password do I use to connect?",
        },
    )
)


# ------------------------------------------------------------- lifecycle
# First-week onboarding emails. Each one names the customer's real next step,
# read from what they have already done; none promises results.


def _next_step(c: Ctx) -> tuple[str, str, str]:
    return (
        _s(c, "next_title", "Pick your goal"),
        _s(
            c,
            "next_detail",
            "Tell us what you want from QuantForg and we will show the next step.",
        ),
        _url(c, "next_url", "/get-started"),
    )


def _progress(c: Ctx) -> str:
    total = int(c.get("total") or 0)
    if not total:
        return ""
    return f"You have done {int(c.get('done') or 0)} of {total} first steps."


_FREE_ITEMS = [
    "The QuantForg Academy: gold trading courses with certificates.",
    "Trading tools: lot size, pip value, margin, risk of ruin and prop challenge checker.",
    "A live XAUUSD chart and the weekly gold outlook.",
    "A trading journal for your own trades.",
    "A 3-day robot trial on a demo account, so you can watch it before you pay.",
]

_register(
    Template(
        key="lifecycle_day1",
        category="product",
        name="Onboarding: day 1",
        description="One day after sign-up: the customer's next first step.",
        subject=lambda c: f"Your next step: {_next_step(c)[0]}",
        preheader=lambda c: _next_step(c)[1],
        blocks=lambda c: [
            Heading("One step at a time"),
            Paragraph(
                f"{_hello(c)} thanks for joining QuantForg. "
                + (
                    f"You told us your goal is: **{_s(c, 'goal_label')}**. "
                    if _s(c, "goal_label")
                    else ""
                )
                + "Here is the one thing to do next:"
            ),
            Callout(_next_step(c)[1], tone="info", title=_next_step(c)[0]),
            Button("Do it now", _next_step(c)[2]),
            *([Paragraph(_progress(c), small=True)] if _progress(c) else []),
        ],
        sample={
            "name": "Amina",
            "goal_label": "Learn to trade gold",
            "next_title": "Finish your first Academy lesson",
            "next_detail": "Free, about 10 minutes. Start with gold basics.",
            "done": 0,
            "total": 4,
        },
        risk_note=True,
    )
)

_register(
    Template(
        key="lifecycle_day3",
        category="product",
        name="Onboarding: day 3",
        description="Three days after sign-up, only if first steps are still open.",
        subject=lambda c: "You are a few minutes away from your first result",
        preheader=lambda c: _progress(c) or _next_step(c)[1],
        blocks=lambda c: [
            Heading("Pick up where you left off"),
            Paragraph(
                f"{_hello(c)} {_progress(c) or 'You have not started your first steps yet.'} "
                "The next one takes only a few minutes:"
            ),
            Callout(_next_step(c)[1], tone="info", title=_next_step(c)[0]),
            Button("Continue", _next_step(c)[2]),
            Divider(),
            Paragraph(
                "Not sure where to start? The Academy's first gold lesson is free and "
                "explains how XAUUSD moves, how big one lot is and how to size a trade.",
                small=True,
            ),
        ],
        sample={
            "name": "Amina",
            "next_title": "Connect an MT5 account",
            "next_detail": "A demo account is the best first step. Your funds stay at your broker.",
            "done": 1,
            "total": 4,
        },
        risk_note=True,
    )
)

_register(
    Template(
        key="lifecycle_day7",
        category="product",
        name="Onboarding: day 7",
        description="A week after sign-up: what is free, and the next open step.",
        subject=lambda c: "Everything you can use free on QuantForg",
        preheader=lambda c: "Courses, tools, a live gold chart, a journal and more.",
        blocks=lambda c: [
            Heading("What is free for you"),
            Paragraph(
                f"{_hello(c)} you have had your QuantForg account for a week. "
                "These are included without a plan:"
            ),
            Steps(
                [
                    i
                    for i in _FREE_ITEMS
                    if c.get("trial_on", True) or "demo account" not in i
                ]
            ),
            Callout(
                _next_step(c)[1],
                tone="info",
                title=f"Your next step: {_next_step(c)[0]}",
            ),
            Button("Continue", _next_step(c)[2]),
            Paragraph(
                "A plan is needed only to run the robot on a live account and to get "
                "signals in real time.",
                small=True,
            ),
        ],
        sample={
            "name": "Amina",
            "next_title": "Start the free 3-day demo trial",
            "next_detail": "The robot trades your demo account so you can watch it work.",
        },
        risk_note=True,
    )
)

_register(
    Template(
        key="connect_invite",
        category="product",
        name="Invite: connect a demo account",
        description=(
            "Sent once, only when the owner decides, to confirmed customers who "
            "have not connected an MT5 account."
        ),
        subject=lambda c: "Your free 3-day robot trial is ready",
        preheader=lambda c: "Connect a demo MT5 account. No payment, no real money.",
        blocks=lambda c: [
            Heading("Watch the robot trade a demo account"),
            Paragraph(
                f"{_hello(c)} you have a QuantForg account, but no MT5 account is "
                "connected yet, so the robot has nothing to work with. A demo "
                "account is enough to try it for 3 days."
            ),
            Steps(
                [
                    "Open a free MT5 demo account with your broker, for example XM or Exness. Skip this if you already have one.",
                    "In QuantForg, open Broker accounts and enter the MT5 login, password and server.",
                    "Open Robot & Risk and press Start free demo trial.",
                ]
            ),
            Button("Connect a demo account", f"{SITE}/broker"),
            Paragraph(
                "No card is needed. The trial works on demo accounts only and stops "
                "by itself after 3 days. Stuck on a step? Write to us at "
                f"{SITE}/support and tell us which one.",
                small=True,
            ),
        ],
        sample={"name": "Amina"},
        risk_note=True,
    )
)


# ------------------------------------------------------------- demo trial
# The free 3-day robot trial on demo accounts. Facts only: when it started,
# when it ends, what it covers. No result is promised.


def _trial_end(c: Ctx) -> str:
    return _s(c, "ends_text", "in 3 days")


_register(
    Template(
        key="account_trial_started",
        category="account",
        name="Demo trial started",
        description="Sent when a customer starts the free 3-day demo robot trial.",
        subject=lambda c: "Your free 3-day robot trial has started",
        preheader=lambda c: (
            f"The robot can trade your MT5 demo account until {_trial_end(c)}."
        ),
        blocks=lambda c: [
            Heading("Your demo trial is on"),
            Paragraph(
                f"{_hello(c)} your free trial has started. Until **{_trial_end(c)}** "
                "the QuantForg robot may trade an MT5 account that MT5 reports as "
                "**demo**. No payment, no real money."
            ),
            Steps(
                [
                    "Connect your MT5 demo account on the Broker page, if you have not yet.",
                    "Open Robot control and press Start.",
                    "Watch the trades, the risk per trade and the daily loss limit on your dashboard.",
                ]
            ),
            Button("Open Robot control", _url(c, "robot_url", "/robot-control-center")),
            Callout(
                "Live accounts are not part of the trial. A demo result does not "
                "guarantee a live result.",
                tone="info",
            ),
        ],
        sample={"name": "Amina", "ends_text": "Friday 2 January, 14:00 UTC"},
        risk_note=True,
    )
)

_register(
    Template(
        key="account_trial_ending",
        category="account",
        name="Demo trial ends in 24 hours",
        description="About a day before the free demo trial ends.",
        subject=lambda c: "Your free robot trial ends tomorrow",
        preheader=lambda c: f"It ends {_trial_end(c)}. Here is what happens next.",
        blocks=lambda c: [
            Heading("One day left"),
            Paragraph(
                f"{_hello(c)} your free demo trial ends **{_trial_end(c)}**. "
                "After that the robot stops opening new trades on your demo "
                "account. Trades already open keep their stop loss and take profit."
            ),
            Paragraph(
                "To keep using the robot, choose a plan. A plan is also what lets "
                "the robot trade a live account."
            ),
            Button("See plans", _url(c, "pricing_url", "/pricing")),
            Paragraph(
                "The Academy, the trading tools, the live gold chart and your "
                "journal stay free.",
                small=True,
            ),
        ],
        sample={"name": "Amina", "ends_text": "tomorrow at 14:00 UTC"},
        risk_note=True,
    )
)

_register(
    Template(
        key="account_trial_ended",
        category="account",
        name="Demo trial ended",
        description="Sent once after the free demo trial ends.",
        subject=lambda c: "Your free robot trial has ended",
        preheader=lambda c: "Choose a plan to keep the robot running.",
        blocks=lambda c: [
            Heading("Your demo trial has ended"),
            Paragraph(
                f"{_hello(c)} your 3-day demo trial has ended, so the robot no "
                "longer opens new trades for you. Your broker connection and "
                "your history stay saved."
            ),
            Button("Choose a plan", _url(c, "pricing_url", "/pricing")),
            Paragraph(
                "Questions about the plans or the robot's risk settings? Reply to "
                "this email and we will help.",
                small=True,
            ),
        ],
        sample={"name": "Amina"},
        risk_note=True,
    )
)


# ------------------------------------------------------------ broker link


_register(
    Template(
        key="account_broker_connected",
        category="account",
        name="MT5 account connected",
        description="MT5 accepted the login for the customer's broker account.",
        subject=lambda c: "Your MT5 account is connected",
        preheader=lambda c: (
            f"{_s(c, 'broker', 'Your broker')} account {_s(c, 'account')} passed verification."
        ),
        blocks=lambda c: [
            Heading("MT5 account connected"),
            Paragraph(
                f"{_hello(c)} MT5 accepted the login for your "
                f"**{_s(c, 'broker', 'broker')}** account **{_s(c, 'account')}** "
                f"({_s(c, 'environment', 'account')})."
            ),
            Details(
                [
                    ("Broker", _s(c, "broker", "—")),
                    ("Server", _s(c, "server", "—")),
                    ("Account", _s(c, "account", "—")),
                    ("Type", _s(c, "environment", "—").capitalize()),
                ]
            ),
            Paragraph(
                "Your funds stay at your broker. The robot is on for a demo account, "
                "and for a real account if you agreed to it when you connected. If "
                "not, press Start in Robot control. It trades only within your risk "
                "limits, when the market gives a setup."
            ),
            Button("Open Robot control", _url(c, "robot_url", "/robot-control-center")),
        ],
        sample={
            "name": "Amina",
            "broker": "Exness",
            "server": "Exness-MT5Trial8",
            "account": "***4821",
            "environment": "demo",
        },
        risk_note=True,
    )
)

_register(
    Template(
        key="account_broker_rejected",
        category="account",
        name="MT5 login rejected",
        description="MT5 refused the login; the saved details were deleted.",
        subject=lambda c: "We could not connect your MT5 account",
        preheader=lambda c: _s(c, "message", "MT5 rejected the login."),
        blocks=lambda c: [
            Heading("MT5 rejected the login"),
            Paragraph(
                f"{_hello(c)} we tried to log in to your "
                f"**{_s(c, 'broker', 'broker')}** account **{_s(c, 'account')}**, "
                "but MT5 refused it."
            ),
            Callout(
                _s(c, "message", "Check the account number, password and server."),
                tone="warning",
                title="Reason from MT5",
            ),
            Steps(
                [
                    "Copy the exact server name from your broker's portal or the MT5 login window.",
                    "Use the master (trading) password, not the investor password.",
                    "Check the account is active and not archived by the broker.",
                ]
            ),
            Paragraph(
                "For your safety the details you entered were deleted. You can try "
                "again at any time."
            ),
            Button("Try again", _url(c, "broker_url", "/broker")),
        ],
        sample={
            "name": "Amina",
            "broker": "Exness",
            "account": "***4821",
            "message": "MT5 rejected the login: check the account number, password and server.",
        },
    )
)


# ---------------------------------------------------------------- render


@dataclass
class Rendered:
    key: str
    category: str
    subject: str
    preheader: str
    html: str
    text: str


def render_template(
    key: str,
    ctx: Ctx | None = None,
    *,
    preferences_url: str | None = None,
    unsubscribe_url: str | None = None,
) -> Rendered:
    t = TEMPLATES.get(key)
    if t is None:
        raise KeyError(f"unknown email template {key}")
    data = dict(ctx or {})
    subject = " ".join(t.subject(data).split())[:150]
    preheader = t.preheader(data)
    gated = CATEGORIES[t.category] is not None
    if t.category in ("auth",):
        reason = "You are receiving this because this address was used on QuantForg."
    elif t.category == "internal":
        reason = "Owner alert for QuantForg operations."
    elif gated:
        reason = (
            f"You are receiving this {CATEGORY_LABELS[t.category]} email because "
            "you have a QuantForg account and these emails are switched on."
        )
    else:
        reason = "You are receiving this because you have a QuantForg account."
    footer = Footer(
        reason=reason,
        preferences_url=(
            (preferences_url or f"{SITE}/settings?tab=Notifications") if gated else None
        ),
        unsubscribe_url=unsubscribe_url if gated else None,
        unsubscribe_label=f"Unsubscribe from {CATEGORY_LABELS[t.category].lower()}",
        risk_note=t.risk_note,
    )
    html_body, text_body = render(
        subject=subject, preheader=preheader, blocks=t.blocks(data), footer=footer
    )
    return Rendered(
        key=key,
        category=t.category,
        subject=subject,
        preheader=preheader,
        html=html_body,
        text=text_body,
    )


def catalog() -> list[dict[str, Any]]:
    return [
        {
            "key": t.key,
            "category": t.category,
            "category_label": CATEGORY_LABELS[t.category],
            "name": t.name,
            "description": t.description,
            "optional": CATEGORIES[t.category] is not None,
            "subject": render_template(t.key, t.sample).subject,
        }
        for t in TEMPLATES.values()
    ]
