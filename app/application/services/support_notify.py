"""Support desk notifications.

- The owner hears about every new ticket, customer reply and request for a
  person (email, push and Telegram when linked).
- The customer hears when support answers (push, Telegram when alerts are on,
  and email).

Fire-and-forget: a failed notification never fails the API call.
"""

from __future__ import annotations

import asyncio
import contextlib
import html
import os
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

APP_URL = "https://www.quantforg.com"

_KIND_TITLES = {
    "new": "New support ticket",
    "reply": "Customer replied",
    "human": "Customer asked for a person",
}


def _testing() -> bool:
    return bool(os.environ.get("PYTEST_CURRENT_TEST"))


def _snippet(text: str, n: int = 240) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _last_message(ticket: dict[str, Any], role: str) -> str:
    for msg in reversed(ticket.get("messages") or []):
        if msg.get("role") == role:
            return str(msg.get("body") or "")
    return str(ticket.get("body") or "")


def _fetch(query: str, *args: Any) -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import fetch

    return fetch(query, *args)


def _owner_user_ids() -> list[str]:
    from app.domain.identity.designated_owner import DESIGNATED_OWNER_EMAIL

    try:
        rows = _fetch(
            "SELECT id::text AS id FROM public.users WHERE lower(email) = $1",
            DESIGNATED_OWNER_EMAIL.lower(),
        )
        return [str(r["id"]) for r in rows]
    except Exception:
        return []


def _user_email(user_id: str) -> str | None:
    try:
        rows = _fetch(
            "SELECT email FROM public.users WHERE id::text = $1 LIMIT 1", user_id
        )
        return str(rows[0]["email"]) if rows and rows[0].get("email") else None
    except Exception:
        return None


def _push(user_id: str, title: str, body: str, url: str) -> None:
    with contextlib.suppress(Exception):
        from app.application.services.web_push_service import push_to_user

        push_to_user(user_id, title, body[:180], url)


def _telegram(user_id: str, text: str, *, require_alerts: bool) -> None:
    with contextlib.suppress(Exception):
        from app.application.services import customer_telegram as ct
        from app.application.services.price_alerts import _linked_chat

        st = ct.status(user_id)
        if not st.get("linked") or (require_alerts and not st.get("alerts_enabled")):
            return
        for _uid, chat_id in _linked_chat(user_id):
            ct.send_message(chat_id, text)


async def _email(to: str | None, subject: str, body_html: str) -> None:
    if not to:
        return
    try:
        from app.application.services.billing_email_service import _send_resend
        from core.config.settings import get_settings

        await _send_resend(
            settings=get_settings(),
            to_email=to,
            subject=subject,
            html=body_html,
        )
    except Exception as exc:
        logger.warning("support_email_failed", error=type(exc).__name__)


def _email_html(title: str, lines: list[str], cta: str, url: str) -> str:
    paras = "".join(
        f'<p style="margin:0 0 12px;color:#334155">{html.escape(x)}</p>' for x in lines
    )
    return (
        '<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;'
        'padding:24px;border:1px solid #e2e8f0;border-radius:12px">'
        f'<h2 style="margin:0 0 16px;color:#0f172a">{html.escape(title)}</h2>{paras}'
        f'<a href="{html.escape(url)}" style="display:inline-block;margin-top:8px;'
        "padding:10px 18px;background:#06b6d4;color:#00111a;border-radius:8px;"
        f'text-decoration:none;font-weight:bold">{html.escape(cta)}</a>'
        '<p style="margin:20px 0 0;font-size:12px;color:#94a3b8">QuantForg support</p>'
        "</div>"
    )


async def _owner_job(ticket: dict[str, Any], kind: str) -> None:
    title = _KIND_TITLES.get(kind, "Support update")
    subject_line = str(ticket.get("subject") or "Support request")
    message = _snippet(_last_message(ticket, "customer"))
    category = str(ticket.get("category") or "general")
    url = f"{APP_URL}/admin/support"
    text = f"🎫 {title}\n{subject_line} · {category}\n\n{message}\n\n{url}"
    owners = await asyncio.to_thread(_owner_user_ids)
    for uid in owners:
        await asyncio.to_thread(
            _push, uid, title, f"{subject_line}: {message}", "/admin/support"
        )
        await asyncio.to_thread(_telegram, uid, text, require_alerts=False)
    from app.domain.identity.designated_owner import DESIGNATED_OWNER_EMAIL

    await _email(
        DESIGNATED_OWNER_EMAIL,
        f"[QuantForg support] {title}: {subject_line}",
        _email_html(
            title,
            [f"{subject_line} ({category})", message or "(no message)"],
            "Open the support inbox",
            url,
        ),
    )


async def _customer_job(ticket: dict[str, Any]) -> None:
    user_id = str(ticket.get("user_id") or ticket.get("customer_id") or "")
    if not user_id:
        return
    reply = _snippet(_last_message(ticket, "staff"))
    subject_line = str(ticket.get("subject") or "your request")
    path = f"/support?ticket={ticket.get('id')}"
    title = "Support replied"
    await asyncio.to_thread(_push, user_id, title, reply, path)
    await asyncio.to_thread(
        _telegram,
        user_id,
        (
            f"💬 QuantForg support replied about “{subject_line}”:\n\n"
            f"{reply}\n\n{APP_URL}{path}"
        ),
        require_alerts=True,
    )
    email = await asyncio.to_thread(_user_email, user_id)
    await _email(
        email,
        f"Re: {subject_line}",
        _email_html(
            "We replied to your support request",
            [reply, "Reply in QuantForg to continue the conversation."],
            "Open my ticket",
            f"{APP_URL}{path}",
        ),
    )


def _spawn(coro: Any) -> None:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        coro.close()
        return
    task = loop.create_task(coro)
    task.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)


def notify_owner(ticket: dict[str, Any] | None, kind: str) -> None:
    """kind: new | reply | human."""
    if not ticket or _testing():
        return
    _spawn(_owner_job(dict(ticket), kind))


def notify_customer(ticket: dict[str, Any] | None) -> None:
    if not ticket or _testing():
        return
    _spawn(_customer_job(dict(ticket)))
