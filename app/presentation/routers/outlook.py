"""Weekly gold outlook (public)."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/outlook", tags=["outlook"])


@router.get("")
async def outlook_list() -> dict[str, Any]:
    from app.application.services import weekly_outlook as wo

    return {"outlooks": await asyncio.to_thread(wo.latest)}
