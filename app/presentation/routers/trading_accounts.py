"""Trading accounts API.

GET  /trading-accounts            accounts opened here, and what can be opened
POST /trading-accounts/demo       open an MT5 demo account
GET  /trading-accounts/{id}       one account with its MT5 login details
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.application.services import trading_accounts as ta
from app.domain.trading_accounts.demo_opener import DemoOpener
from app.presentation.dependencies.auth import CurrentUser
from core.config.settings import Settings, get_settings

router = APIRouter(prefix="/trading-accounts", tags=["trading-accounts"])

Config = Annotated[Settings, Depends(get_settings)]


class DemoBody(BaseModel):
    name: str = Field(max_length=120)
    phone: str = Field(max_length=30)
    balance: int
    leverage: int


def demo_opener(settings: Config) -> ta.Opener | None:
    secret = settings.mt5_demo_api_token
    token = secret.get_secret_value().strip() if secret else ""
    server = (settings.mt5_demo_server or "").strip()
    kind = (settings.mt5_demo_account_type or "").strip()
    company = (settings.mt5_demo_company or "").strip()
    if not (token and server and kind and company):
        return None
    return DemoOpener(token=token, server=server, account_type=kind, company=company)


Opener = Annotated[ta.Opener | None, Depends(demo_opener)]


async def _run(call: Callable[..., Any], *a: Any, **k: Any) -> Any:
    try:
        return await asyncio.to_thread(call, *a, **k)
    except ta.AccountError as exc:
        raise HTTPException(
            status_code=exc.status,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.get("")
async def my_accounts(user: CurrentUser, opener: Opener) -> dict[str, Any]:
    out: dict[str, Any] = await _run(ta.overview, user.id, opener=opener)
    return out


@router.post("/demo")
async def open_demo(
    body: DemoBody, user: CurrentUser, opener: Opener
) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        ta.open_demo,
        user.id,
        email=user.email,
        name=body.name,
        phone=body.phone,
        balance=body.balance,
        leverage=body.leverage,
        opener=opener,
    )
    return out


@router.get("/{account_id}")
async def one_account(
    account_id: UUID, user: CurrentUser, response: Response
) -> dict[str, Any]:
    response.headers["Cache-Control"] = "no-store"
    out: dict[str, Any] = await _run(ta.credentials, user.id, account_id)
    return out
