# ruff: noqa: E501
"""Send QuantForg emails through Resend, the same way every time.

• Renders a catalog template to HTML + plain text.
• Optional categories respect the user's email preferences and carry
  RFC 8058 one-click unsubscribe headers (Gmail/Yahoo/Apple requirement).
• Every attempt is logged in ``email_messages`` (no bodies, no secrets).
• Never raises to callers: a failed email must not fail the request that
  triggered it. Returns a result the caller may inspect.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import os
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

import httpx

from app.application.services.email.catalog import (
    CATEGORIES,
    TEMPLATES,
    render_template,
)
from app.application.services.email.layout import SITE
from core.logging import get_logger

logger = get_logger(__name__)

API_ORIGIN = os.environ.get(
    "QF_PUBLIC_API_ORIGIN", "https://quantforg-production-a5773849.up.railway.app"
).rstrip("/")
DEFAULT_FROM = "QuantForg <noreply@quantforg.com>"
PREFS = ("trading", "product", "marketing")

_CREATE = """
CREATE TABLE IF NOT EXISTS public.email_messages (
    id TEXT PRIMARY KEY,
    template_key TEXT NOT NULL,
    category TEXT NOT NULL,
    to_email TEXT NOT NULL,
    user_id TEXT,
    subject TEXT NOT NULL,
    status TEXT NOT NULL,
    provider_id TEXT,
    error TEXT,
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS email_messages_created ON public.email_messages (created_at DESC);
CREATE INDEX IF NOT EXISTS email_messages_user ON public.email_messages (user_id, created_at DESC);
CREATE UNIQUE INDEX IF NOT EXISTS email_messages_idem
    ON public.email_messages (idempotency_key) WHERE idempotency_key IS NOT NULL
        AND status = 'sent';
ALTER TABLE public.email_messages ENABLE ROW LEVEL SECURITY
"""
_schema_ready = False
_MEMORY_LOG: list[dict[str, Any]] = []
_MEMORY_PREFS: dict[tuple[str, str], bool] = {}


@dataclass
class SendResult:
    status: str  # sent | skipped | failed
    reason: str = ""
    provider_id: str | None = None

    @property
    def ok(self) -> bool:
        return self.status == "sent"


# ---------------------------------------------------------------- storage


def _testing() -> bool:
    return bool(os.environ.get("PYTEST_CURRENT_TEST"))


def _db() -> bool:
    global _schema_ready
    if _testing():
        return False
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
    )

    if not direct_postgres_available():
        return False
    if not _schema_ready:
        for stmt in _CREATE.strip().split(";"):
            if stmt.strip():
                execute(stmt)
        _schema_ready = True
    return True


def reset_for_tests() -> None:
    _MEMORY_LOG.clear()
    _MEMORY_PREFS.clear()


def _log(row: dict[str, Any]) -> None:
    try:
        if _db():
            from app.infrastructure.persistence.direct_postgres import execute

            execute(
                "INSERT INTO public.email_messages (id, template_key, category, "
                "to_email, user_id, subject, status, provider_id, error, "
                "idempotency_key) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)",
                row["id"],
                row["template_key"],
                row["category"],
                row["to_email"],
                row.get("user_id"),
                row["subject"],
                row["status"],
                row.get("provider_id"),
                row.get("error"),
                row.get("idempotency_key"),
            )
        else:
            _MEMORY_LOG.append(row)
    except Exception:
        logger.exception("email_log_failed", template_key=row.get("template_key"))


def recent(limit: int = 100) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT id, template_key, category, to_email, status, provider_id, "
            "error, subject, created_at FROM public.email_messages "
            "ORDER BY created_at DESC LIMIT $1",
            limit,
        )
        return [{**dict(r), "created_at": r["created_at"].isoformat()} for r in rows]
    return list(reversed(_MEMORY_LOG))[:limit]


def stats() -> dict[str, int]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT status, count(*) AS n FROM public.email_messages "
            "WHERE created_at > now() - interval '30 days' GROUP BY status"
        )
        return {str(r["status"]): int(r["n"]) for r in rows}
    out: dict[str, int] = {}
    for r in _MEMORY_LOG:
        out[r["status"]] = out.get(r["status"], 0) + 1
    return out


def already_sent(idempotency_key: str) -> bool:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return bool(
            fetch(
                "SELECT 1 FROM public.email_messages WHERE idempotency_key = $1 "
                "AND status = 'sent' LIMIT 1",
                idempotency_key,
            )
        )
    return any(
        r.get("idempotency_key") == idempotency_key and r["status"] == "sent"
        for r in _MEMORY_LOG
    )


# ------------------------------------------------------------ preferences


def _secret() -> bytes:
    from core.config import get_settings

    s = get_settings().secret_key
    getter = getattr(s, "get_secret_value", None)
    raw = str(getter() if callable(getter) else (s or "qf"))
    return hashlib.sha256(("email-prefs:" + raw).encode()).digest()


def unsubscribe_token(user_id: str, pref: str) -> str:
    return hmac.new(
        _secret(), f"{user_id}|{pref}".encode(), hashlib.sha256
    ).hexdigest()[:32]


def verify_token(user_id: str, pref: str, token: str) -> bool:
    return hmac.compare_digest(unsubscribe_token(user_id, pref), (token or "")[:32])


def unsubscribe_query(user_id: str, pref: str) -> str:
    return urlencode({"u": user_id, "c": pref, "t": unsubscribe_token(user_id, pref)})


def pref_enabled(user_id: str | None, pref: str) -> bool:
    """Trading/product emails are on unless switched off; marketing is opt-in."""
    if not user_id:
        return pref != "marketing"
    if not _db():
        return _MEMORY_PREFS.get((user_id, pref), pref != "marketing")
    from app.infrastructure.persistence.direct_postgres import fetch

    try:
        if pref == "marketing":
            rows = fetch(
                "SELECT email_marketing FROM public.user_settings WHERE user_id = $1::uuid",
                user_id,
            )
            return bool(rows and rows[0]["email_marketing"])
        rows = fetch(
            "SELECT email FROM public.notification_preferences "
            "WHERE user_id = $1::uuid AND category = $2",
            user_id,
            pref,
        )
        if rows and not rows[0]["email"]:
            return False
        if pref == "product":
            # The older "Product emails" switch in Settings also counts.
            settings_rows = fetch(
                "SELECT email_product FROM public.user_settings WHERE user_id = $1::uuid",
                user_id,
            )
            if settings_rows and settings_rows[0]["email_product"] is False:
                return False
        return True
    except Exception:
        logger.exception("email_pref_lookup_failed", pref=pref)
        return pref != "marketing"


def set_pref(user_id: str, pref: str, enabled: bool) -> None:
    if pref not in PREFS:
        raise ValueError("unknown preference")
    if not _db():
        _MEMORY_PREFS[(user_id, pref)] = enabled
        return
    from app.infrastructure.persistence.direct_postgres import execute

    if pref == "marketing":
        execute(
            "UPDATE public.user_settings SET email_marketing = $2, updated_at = now() "
            "WHERE user_id = $1::uuid",
            user_id,
            enabled,
        )
        return
    if pref == "product":
        execute(
            "UPDATE public.user_settings SET email_product = $2, updated_at = now() "
            "WHERE user_id = $1::uuid",
            user_id,
            enabled,
        )
    execute(
        "INSERT INTO public.notification_preferences (user_id, category, in_app, email) "
        "VALUES ($1::uuid, $2, TRUE, $3) ON CONFLICT (user_id, category) DO UPDATE "
        "SET email = EXCLUDED.email, updated_at = now()",
        user_id,
        pref,
        enabled,
    )
    if pref == "trading":
        # The older weekly-email switch follows the trading preference.
        with _suppress():
            from app.application.services import weekly_email

            if not enabled:
                weekly_email.unsubscribe(user_id)


class _suppress:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *exc: Any) -> bool:
        if exc[0] is not None:
            logger.warning("email_pref_side_effect_failed", error=str(exc[1])[:120])
        return True


# ------------------------------------------------------------------ send

_TAG_RE = re.compile(r"[^A-Za-z0-9_-]")


def _from_address(auth: bool) -> str:
    from core.config import get_settings

    if auth and os.environ.get("EMAIL_FROM_AUTH", "").strip():
        return os.environ["EMAIL_FROM_AUTH"].strip()
    configured = (get_settings().billing_email_from or "").strip()
    return configured or DEFAULT_FROM


def _api_key() -> str:
    from core.config import get_settings

    key = get_settings().resend_api_key
    return key.get_secret_value().strip() if key else ""


def provider_configured() -> bool:
    return bool(_api_key())


async def send(
    template_key: str,
    to: str,
    ctx: dict[str, Any] | None = None,
    *,
    user_id: str | None = None,
    idempotency_key: str | None = None,
    timeout: float = 15.0,  # noqa: ASYNC109 - per-request HTTP timeout
    force: bool = False,
) -> SendResult:
    """Render and send one email. ``force`` skips the preference check (tests)."""
    to = (to or "").strip()
    if "@" not in to or len(to) > 254:
        return SendResult("skipped", "invalid_recipient")
    template = TEMPLATES.get(template_key)
    if template is None:
        logger.warning("email_unknown_template", template_key=template_key)
        return SendResult("skipped", "unknown_template")
    pref = CATEGORIES[template.category]
    if pref and not force and not await asyncio.to_thread(pref_enabled, user_id, pref):
        return SendResult("skipped", "user_opted_out")
    if idempotency_key:
        duplicate: bool = await asyncio.to_thread(already_sent, idempotency_key)
        if duplicate:
            return SendResult("skipped", "duplicate")

    unsubscribe_url = None
    headers: dict[str, str] = {}
    if pref and user_id:
        q = unsubscribe_query(user_id, pref)
        unsubscribe_url = f"{SITE}/unsubscribe?{q}"
        headers["List-Unsubscribe"] = (
            f"<{API_ORIGIN}/api/v1/email/unsubscribe/one-click?{q}>"
        )
        headers["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    rendered = render_template(template_key, ctx, unsubscribe_url=unsubscribe_url)
    row: dict[str, Any] = {
        "id": uuid4().hex,
        "template_key": template_key,
        "category": template.category,
        "to_email": to.lower(),
        "user_id": user_id,
        "subject": rendered.subject,
        "idempotency_key": idempotency_key,
    }
    api_key = _api_key()
    if not api_key or _testing():
        row.update(status="skipped", error="email_provider_not_configured")
        await asyncio.to_thread(_log, row)
        return SendResult("skipped", "email_provider_not_configured")

    body: dict[str, Any] = {
        "from": _from_address(template.category == "auth"),
        "to": [to],
        "subject": rendered.subject,
        "html": rendered.html,
        "text": rendered.text,
        "tags": [
            {"name": "category", "value": _TAG_RE.sub("_", template.category)},
            {"name": "template", "value": _TAG_RE.sub("_", template_key)},
        ],
    }
    reply_to = os.environ.get("EMAIL_REPLY_TO", "").strip()
    if reply_to:
        body["reply_to"] = reply_to
    if headers:
        body["headers"] = headers
    req_headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if idempotency_key:
        req_headers["Idempotency-Key"] = idempotency_key[:256]
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                "https://api.resend.com/emails", headers=req_headers, json=body
            )
        if resp.status_code >= 400:
            detail = ""
            with contextlib.suppress(ValueError):
                detail = str((resp.json() or {}).get("message") or "")[:200]
            raise RuntimeError(f"resend_{resp.status_code}: {detail}")
        provider_id = str((resp.json() or {}).get("id") or "") or None
        row.update(status="sent", provider_id=provider_id)
        await asyncio.to_thread(_log, row)
        logger.info("email_sent", template_key=template_key, category=template.category)
        return SendResult("sent", provider_id=provider_id)
    except Exception as exc:
        row.update(status="failed", error=str(exc)[:300])
        await asyncio.to_thread(_log, row)
        logger.warning(
            "email_send_failed", template_key=template_key, error=str(exc)[:200]
        )
        return SendResult("failed", str(exc)[:200])


def send_background(
    template_key: str,
    to: str,
    ctx: dict[str, Any] | None = None,
    **kwargs: Any,
) -> None:
    """Fire-and-forget from sync or async code. Never raises."""
    if _testing():
        return
    coro = send(template_key, to, ctx, **kwargs)
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        import threading

        threading.Thread(target=lambda: asyncio.run(coro), daemon=True).start()
        return
    task = loop.create_task(coro)
    _BACKGROUND.add(task)
    task.add_done_callback(_BACKGROUND.discard)


_BACKGROUND: set[asyncio.Task[Any]] = set()


def user_contact(user_id: str) -> tuple[str | None, str]:
    """(email, display name) for a user id; (None, '') when unknown."""
    if not _db():
        return None, ""
    from app.infrastructure.persistence.direct_postgres import fetch

    try:
        rows = fetch(
            "SELECT email, COALESCE(display_name, '') AS name FROM public.users "
            "WHERE id = $1::uuid",
            user_id,
        )
    except Exception:
        return None, ""
    if not rows:
        return None, ""
    return (str(rows[0]["email"]) if rows[0]["email"] else None), str(
        rows[0]["name"] or ""
    )
