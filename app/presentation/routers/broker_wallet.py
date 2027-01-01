"""Broker wallet API (practice money, owner/admin only for now).

GET  /broker-wallet                          balance, methods, history
POST /broker-wallet/requests                 deposit or withdrawal
POST /broker-wallet/requests/{id}/cancel     take back a waiting withdrawal
GET  /broker-wallet/desk                     finance desk
POST /broker-wallet/desk/requests/{id}       approve or reject a withdrawal
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.application.services import broker_wallet as bw
from app.domain.enums.user import UserRole
from app.presentation.dependencies.auth import require_roles

router = APIRouter(prefix="/broker-wallet", tags=["broker-wallet"])

AdminUser = Annotated[
    AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))
]


class RequestBody(BaseModel):
    kind: str = Field(pattern="^(deposit|withdrawal)$")
    method: str = Field(max_length=32)
    amount: str = Field(max_length=20)
    idempotency_key: str = Field(min_length=8, max_length=64)


class DecisionBody(BaseModel):
    action: str = Field(pattern="^(approve|reject)$")
    note: str = Field(default="", max_length=300)


async def _run(call: Callable[..., dict[str, Any]], *a: Any, **k: Any) -> Any:
    try:
        return await asyncio.to_thread(call, *a, **k)
    except bw.WalletError as exc:
        raise HTTPException(
            status_code=exc.status,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.get("")
async def my_wallet(user: AdminUser) -> dict[str, Any]:
    out: dict[str, Any] = await _run(bw.overview, user.id)
    return out


@router.post("/requests")
async def create_request(body: RequestBody, user: AdminUser) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        bw.create_request,
        user.id,
        kind=body.kind,
        method=body.method,
        amount=body.amount,
        idempotency_key=body.idempotency_key,
    )
    return out


@router.post("/requests/{request_id}/cancel")
async def cancel_request(request_id: UUID, user: AdminUser) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        bw.decide, request_id, status="cancelled", actor_id=user.id, own_only=True
    )
    return out


@router.get("/desk")
async def finance_desk(_user: AdminUser) -> dict[str, Any]:
    out: dict[str, Any] = await _run(bw.desk)
    return out


@router.post("/desk/requests/{request_id}")
async def decide_request(
    request_id: UUID, body: DecisionBody, user: AdminUser
) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        bw.decide,
        request_id,
        status="completed" if body.action == "approve" else "rejected",
        actor_id=user.id,
        note=body.note.strip(),
    )
    return out
