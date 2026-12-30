"""Email API: Supabase auth hook, preferences, unsubscribe and the Email Center."""

from __future__ import annotations

import asyncio
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.application.services.email import auth_hook, sender
from app.application.services.email.catalog import (
    CATEGORY_LABELS,
    TEMPLATES,
    catalog,
    render_template,
)
from app.domain.enums.user import UserRole
from app.presentation.dependencies.auth import CurrentUser, require_roles

router = APIRouter(prefix="/email", tags=["email"])
Owner = Annotated[AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))]

PREF_LABELS = {
    "trading": "Trading updates",
    "product": "Product updates and Academy",
    "marketing": "News and offers",
}
PREF_HINTS = {
    "trading": "Weekly robot summary and copy trading updates.",
    "product": "New features, course certificates and learning tips.",
    "marketing": "Occasional news and offers. Off unless you turn it on.",
}


# ---------------------------------------------------------------- auth hook


@router.post("/auth-hook")
async def supabase_send_email_hook(request: Request) -> JSONResponse:
    """Supabase Auth → Send Email hook (HTTPS)."""
    body = await request.body()
    headers = {k.lower(): v for k, v in request.headers.items()}
    try:
        auth_hook.verify(body, headers)
        payload = json.loads(body.decode("utf-8") or "{}")
        if not isinstance(payload, dict):
            raise auth_hook.HookError(400, "Body must be a JSON object")
        await auth_hook.handle(payload)
    except auth_hook.HookError as exc:
        return JSONResponse(
            {"error": {"http_code": exc.status, "message": str(exc)}},
            status_code=exc.status,
        )
    except ValueError:
        return JSONResponse(
            {"error": {"http_code": 400, "message": "Invalid JSON"}}, status_code=400
        )
    return JSONResponse({})


# ------------------------------------------------------------- preferences


def _pref_view(user_id: str) -> list[dict[str, Any]]:
    return [
        {
            "key": pref,
            "label": PREF_LABELS[pref],
            "hint": PREF_HINTS[pref],
            "enabled": sender.pref_enabled(user_id, pref),
        }
        for pref in sender.PREFS
    ]


class PrefIn(BaseModel):
    key: str = Field(pattern="^(trading|product|marketing)$")
    enabled: bool


@router.get("/preferences")
async def get_preferences(user: CurrentUser) -> dict[str, Any]:
    prefs = await asyncio.to_thread(_pref_view, str(user.id))
    return {
        "preferences": prefs,
        "always_on": [
            CATEGORY_LABELS[c] for c in ("auth", "security", "billing", "support")
        ],
    }


@router.put("/preferences")
async def put_preference(body: PrefIn, user: CurrentUser) -> dict[str, Any]:
    await asyncio.to_thread(sender.set_pref, str(user.id), body.key, body.enabled)
    return {"preferences": await asyncio.to_thread(_pref_view, str(user.id))}


# ------------------------------------------------------------- unsubscribe


def _check(u: str, c: str, t: str) -> None:
    if c not in sender.PREFS or not u or not sender.verify_token(u, c, t):
        raise HTTPException(
            status_code=400, detail="This unsubscribe link is not valid."
        )


@router.get("/unsubscribe")
async def unsubscribe_info(u: str = "", c: str = "", t: str = "") -> dict[str, Any]:
    _check(u, c, t)
    enabled = await asyncio.to_thread(sender.pref_enabled, u, c)
    return {"category": c, "label": PREF_LABELS[c], "subscribed": enabled}


class UnsubIn(BaseModel):
    u: str
    c: str
    t: str
    subscribe: bool = False


@router.post("/unsubscribe")
async def unsubscribe(body: UnsubIn) -> dict[str, Any]:
    _check(body.u, body.c, body.t)
    await asyncio.to_thread(sender.set_pref, body.u, body.c, body.subscribe)
    return {
        "category": body.c,
        "label": PREF_LABELS[body.c],
        "subscribed": body.subscribe,
    }


@router.post("/unsubscribe/one-click")
async def one_click(u: str = "", c: str = "", t: str = "") -> dict[str, Any]:
    """RFC 8058 one-click target (mail clients POST here, no login)."""
    _check(u, c, t)
    await asyncio.to_thread(sender.set_pref, u, c, False)
    return {"ok": True}


# ------------------------------------------------------------ Email Center


@router.get("/admin/overview")
async def admin_overview(_: Owner) -> dict[str, Any]:
    recent = await asyncio.to_thread(sender.recent, 100)
    stats = await asyncio.to_thread(sender.stats)
    return {
        "provider_configured": sender.provider_configured(),
        "auth_hook_configured": auth_hook.hook_configured(),
        "auth_hook_url": f"{sender.API_ORIGIN}/api/v1/email/auth-hook",
        "templates": catalog(),
        "stats_30d": stats,
        "recent": recent,
    }


@router.get("/admin/render/{key}")
async def admin_render(key: str, _: Owner) -> dict[str, Any]:
    template = TEMPLATES.get(key)
    if template is None:
        raise HTTPException(status_code=404, detail="Unknown template")
    rendered = render_template(
        key, template.sample, unsubscribe_url="https://www.quantforg.com/unsubscribe"
    )
    return {
        "key": key,
        "subject": rendered.subject,
        "preheader": rendered.preheader,
        "html": rendered.html,
        "text": rendered.text,
    }


@router.get("/admin/preview/{key}", response_class=HTMLResponse)
async def admin_preview(key: str, _: Owner, format: str = "html") -> Any:
    template = TEMPLATES.get(key)
    if template is None:
        raise HTTPException(status_code=404, detail="Unknown template")
    rendered = render_template(
        key, template.sample, unsubscribe_url="https://www.quantforg.com/unsubscribe"
    )
    if format == "text":
        return HTMLResponse(
            "<pre style='white-space:pre-wrap;font:14px/1.6 ui-monospace,monospace;"
            "padding:24px'>" + _escape(rendered.text) + "</pre>"
        )
    return HTMLResponse(rendered.html)


def _escape(text: str) -> str:
    import html

    return html.escape(text)


class TestIn(BaseModel):
    key: str


@router.post("/admin/test")
async def admin_send_test(body: TestIn, user: Owner) -> dict[str, Any]:
    template = TEMPLATES.get(body.key)
    if template is None:
        raise HTTPException(status_code=404, detail="Unknown template")
    to = str(getattr(user, "email", "") or "")
    if "@" not in to:
        raise HTTPException(status_code=400, detail="Your account has no email address")
    result = await sender.send(
        body.key,
        to,
        {**template.sample, "email": to},
        user_id=str(user.id),
        force=True,
    )
    if result.status == "failed":
        raise HTTPException(status_code=502, detail=f"Send failed: {result.reason}")
    return {"status": result.status, "reason": result.reason, "to": to}


# ------------------------------------------- invite to connect a demo account


@router.get("/admin/connect-invite")
async def connect_invite_preview(_: Owner) -> dict[str, Any]:
    from app.application.services import connect_invite

    try:
        return await connect_invite.preview()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Audience unavailable") from exc


class InviteIn(BaseModel):
    expected: int = Field(ge=1, le=500)


@router.post("/admin/connect-invite")
async def connect_invite_send(body: InviteIn, _: Owner) -> dict[str, Any]:
    from app.application.services import connect_invite

    return await connect_invite.send_now(expected=body.expected)
