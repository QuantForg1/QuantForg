"""Signal board API — free for every signed-in user. Read-only."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException

from app.presentation.dependencies.auth import CurrentUser

router = APIRouter(tags=["signals"])


@router.get("/signal/board")
async def get_signal_board(user: CurrentUser) -> dict[str, Any]:
    from app.application.services.admin_management import feature_allowed
    from app.application.services.signal_board import cached_signal_board

    operator = str(user.role).strip().lower() in {"owner", "admin"}
    if not operator and not await asyncio.to_thread(
        feature_allowed, user.id, "signals"
    ):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "access_removed",
                "message": "Signal access was removed for your account. "
                "Contact support.",
            },
        )
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(cached_signal_board), timeout=25.0
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "signal_unavailable",
                "message": "Market data is temporarily unavailable. Try again shortly.",
            },
        ) from exc
