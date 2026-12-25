"""Public trader profiles and personal alert webhooks."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.presentation.dependencies.auth import CurrentUser

router = APIRouter(tags=["traders"])


class ProfileBody(BaseModel):
    handle: str = Field(min_length=3, max_length=24)
    enabled: bool = False
    account_id: str | None = None
    show_money: bool = False
    bio: str | None = Field(default=None, max_length=280)


@router.get("/traders/me/profile")
async def my_profile(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import public_profiles as pp, qf_connect as qc

    s = await asyncio.to_thread(pp.get_settings, str(user.id))
    accounts = await asyncio.to_thread(qc.list_accounts, str(user.id))
    return {
        "settings": s,
        "accounts": [
            {
                "id": a["id"],
                "label": a["label"],
                "source": a["source"],
                "trade_mode": a["trade_mode"],
                "online": a["online"],
            }
            for a in accounts
        ],
    }


@router.put("/traders/me/profile")
async def save_my_profile(body: ProfileBody, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import public_profiles as pp

    try:
        s = await asyncio.to_thread(pp.save_settings, str(user.id), body.model_dump())
    except pp.ProfileError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"settings": s}


@router.get("/traders/{handle}")
async def trader_public(handle: str) -> dict[str, Any]:
    from app.application.services import public_profiles as pp

    out = await asyncio.to_thread(pp.public_profile, handle)
    if out is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return out


# ------------------------------------------------------------------ hooks


@router.get("/hooks/me")
async def my_hook(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import alert_hooks as ah

    return {
        "enabled": await asyncio.to_thread(ah.has_hook, str(user.id)),
        "events": await asyncio.to_thread(ah.events, str(user.id)),
    }


@router.post("/hooks/me/rotate")
async def rotate_hook(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import alert_hooks as ah

    token = await asyncio.to_thread(ah.create_or_rotate, str(user.id))
    return {"token": token, "path": f"/api/v1/hooks/tv/{token}"}


@router.delete("/hooks/me")
async def delete_hook(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import alert_hooks as ah

    await asyncio.to_thread(ah.delete, str(user.id))
    return {"ok": True}


@router.post("/hooks/tv/{token}")
async def receive_hook(token: str, request: Request) -> dict[str, Any]:
    """TradingView posts the alert message here (text or JSON)."""
    from app.application.services import alert_hooks as ah

    raw = await request.body()
    if len(raw) > 16_000:
        raise HTTPException(status_code=413, detail="Alert too large")
    try:
        return await asyncio.to_thread(ah.receive, token, raw)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Unknown alert URL") from exc
    except ah.HookError as exc:
        raise HTTPException(
            status_code=429 if "Too many" in str(exc) else 422, detail=str(exc)
        ) from exc
