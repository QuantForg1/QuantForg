"""Personal alert webhooks."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.presentation.dependencies.auth import CurrentUser

router = APIRouter(tags=["traders"])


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
