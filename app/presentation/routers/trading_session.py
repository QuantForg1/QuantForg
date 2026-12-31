"""Authenticated trading session — status and owned-account robot control.

Does not duplicate ITE ops. Robot mutations require an owned live broker
connection. Traders may control their own account robot (CONTROL_OWN_ROBOT).
Owner/admin global kill-switch and mode remain on /ite/ops.
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Request

from app.application.services.trading_session import (
    ControlTradingRobotUseCase,
    GetTradingSessionUseCase,
)
from app.presentation.dependencies.auth import CurrentUser, get_client_meta
from app.presentation.dependencies.mt5 import get_mt5_adapter, get_mt5_uow_factory
from app.presentation.dependencies.weltrade import WeltradeSvc
from core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/trading", tags=["trading-session"])


def _session_uc() -> GetTradingSessionUseCase:
    return GetTradingSessionUseCase(
        uow_factory=get_mt5_uow_factory(),
        adapter=get_mt5_adapter(),
    )


def _control_uc() -> ControlTradingRobotUseCase:
    return ControlTradingRobotUseCase(
        uow_factory=get_mt5_uow_factory(),
        adapter=get_mt5_adapter(),
    )


async def _bind_owned_session(user: CurrentUser, weltrade: WeltradeSvc) -> None:
    """Let a slow ownership bind finish if the HTTP request is cancelled."""
    task = asyncio.create_task(
        weltrade.ensure_user_session_bound(
            user_id=user.id, role=str(getattr(user, "role", "") or "")
        )
    )
    try:
        await asyncio.wait_for(asyncio.shield(task), timeout=12.0)
    except TimeoutError:
        logger.warning("trading_account_bind_timeout", user_id=str(user.id))
    except Exception:
        logger.warning(
            "trading_account_bind_failed",
            user_id=str(user.id),
            error_type="bind_failed",
        )


@router.get("/session")
async def get_trading_session(
    user: CurrentUser, weltrade: WeltradeSvc
) -> dict[str, object]:
    # Owner/admin adopt after Railway redeploy loses ephemeral profile/DB bind.
    # Best-effort: a bind failure must not 500 the whole workspace.
    diag: dict[str, object] = {"reason": None, "adopted": False}
    task = asyncio.create_task(
        weltrade.ensure_user_session_bound(
            user_id=user.id, role=str(getattr(user, "role", "") or "")
        )
    )
    try:
        # Shield so a slow gateway probe still commits ownership.
        bound = await asyncio.wait_for(asyncio.shield(task), timeout=12.0)
        if isinstance(bound, dict):
            diag = bound
    except TimeoutError:
        logger.warning(
            "trading_session_bind_timeout",
            user_id=str(user.id),
        )
        diag = {"reason": "bind_timeout", "adopted": False}
    except Exception:
        logger.warning(
            "trading_session_bind_failed",
            user_id=str(user.id),
            error_type="bind_failed",
        )
        diag = {"reason": "bind_failed", "adopted": False}
    payload = await _session_uc().execute(user_id=user.id)
    if not payload.get("owned"):
        payload["ownership_block_reason"] = str(diag.get("reason") or "") or None
        # A customer's account runs on its own terminal, not the shared one.
        from app.application.services.customer_session_view import session_fields

        payload.update(await asyncio.to_thread(session_fields, user.id))
    else:
        payload["ownership_block_reason"] = None
    return payload


@router.get("/account")
async def get_trading_account(
    user: CurrentUser, weltrade: WeltradeSvc
) -> dict[str, object]:
    await _bind_owned_session(user, weltrade)
    return await _session_uc().execute(user_id=user.id)


@router.get("/robot/status")
async def get_robot_status(
    user: CurrentUser, weltrade: WeltradeSvc
) -> dict[str, object]:
    await _bind_owned_session(user, weltrade)
    return await _session_uc().execute(user_id=user.id)


@router.post("/robot/start")
async def start_robot(request: Request, user: CurrentUser) -> dict[str, object]:
    ip, ua = get_client_meta(request)
    return await _control_uc().execute(
        user_id=user.id,
        role=str(user.role or ""),
        display_name=user.display_name or user.email or str(user.id),
        action="start",
        ip=ip,
        user_agent=ua,
    )


@router.post("/robot/pause")
async def pause_robot(request: Request, user: CurrentUser) -> dict[str, object]:
    ip, ua = get_client_meta(request)
    return await _control_uc().execute(
        user_id=user.id,
        role=str(user.role or ""),
        display_name=user.display_name or user.email or str(user.id),
        action="pause",
        ip=ip,
        user_agent=ua,
    )


@router.post("/robot/stop")
async def stop_robot(request: Request, user: CurrentUser) -> dict[str, object]:
    ip, ua = get_client_meta(request)
    return await _control_uc().execute(
        user_id=user.id,
        role=str(user.role or ""),
        display_name=user.display_name or user.email or str(user.id),
        action="stop",
        ip=ip,
        user_agent=ua,
    )
