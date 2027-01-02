"""Broker wallet API.

GET  /broker-wallet                            balance, coins, history
POST /broker-wallet/deposits                   open a deposit, get the address
POST /broker-wallet/withdrawals                ask for a withdrawal
GET  /broker-wallet/requests/{id}              one request, checked with provider
POST /broker-wallet/requests/{id}/cancel       take back a waiting withdrawal
POST /broker-wallet/ipn                        signed crypto notification
POST /broker-wallet/binance                    Binance Pay says "look again"
GET  /broker-wallet/desk                       finance desk (owner/admin)
POST /broker-wallet/desk/withdrawals/{id}      start, sent, reject
POST /broker-wallet/desk/deposits/{id}         mark paid, or reject a reviewed one
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.application.services import broker_wallet as bw, identity_verification as iv
from app.domain.billing.binance_pay import BinancePayClient
from app.domain.billing.nowpayments import (
    NowPaymentsLiveClient,
    verify_ipn_signature,
)
from app.domain.enums.user import UserRole
from app.presentation.dependencies.auth import CurrentUser, require_roles
from core.config.settings import Settings, get_settings

router = APIRouter(prefix="/broker-wallet", tags=["broker-wallet"])

AdminUser = Annotated[
    AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))
]
Config = Annotated[Settings, Depends(get_settings)]
SITE = "https://www.quantforg.com"
STAFF = {UserRole.OWNER.value, UserRole.ADMIN.value}


class DepositBody(BaseModel):
    coin: str = Field(max_length=32)
    amount: str = Field(max_length=20)
    idempotency_key: str = Field(min_length=8, max_length=64)


class WithdrawalBody(DepositBody):
    address: str = Field(default="", max_length=120)


class WithdrawalDecision(BaseModel):
    action: str = Field(pattern="^(start|sent|reject)$")
    note: str = Field(default="", max_length=300)
    txid: str = Field(default="", max_length=160)


class DepositDecision(BaseModel):
    action: str = Field(pattern="^(paid|reject)$")
    amount: str = Field(default="", max_length=20)
    txid: str = Field(default="", max_length=160)
    note: str = Field(default="", max_length=300)


def _secret(value: Any) -> str:
    return str(value.get_secret_value()).strip() if value else ""


def payment_providers(settings: Config) -> bw.Providers:
    key = _secret(settings.nowpayments_api_key)
    crypto = key and _secret(settings.nowpayments_ipn_secret)
    bn_key = _secret(settings.binance_pay_api_key)
    bn_secret = _secret(settings.binance_pay_secret_key)
    binance = None
    if bn_key and bn_secret:
        client = BinancePayClient(api_key=bn_key, secret_key=bn_secret)
        binance = client if client.usable() else None
    return bw.Providers(
        crypto=(
            NowPaymentsLiveClient(api_key=key, base_url=settings.nowpayments_api_base)
            if crypto
            else None
        ),
        binance=binance,
    )


Pay = Annotated[bw.Providers, Depends(payment_providers)]


def api_base(settings: Settings) -> str:
    base = (settings.public_api_url or "").rstrip("/")
    domain = str(settings.railway_public_domain or "").strip()
    if not base and domain:
        base = f"https://{domain}/api/v1"
    base = base or "https://quantforg-production-a5773849.up.railway.app/api/v1"
    return base


async def _run(call: Callable[..., Any], *a: Any, **k: Any) -> Any:
    try:
        return await asyncio.to_thread(call, *a, **k)
    except bw.WalletError as exc:
        raise HTTPException(
            status_code=exc.status,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


async def verified_user(user: CurrentUser) -> AuthUserDTO:
    """Money goes in or out only for a person whose identity is confirmed."""

    def check() -> None:
        try:
            verified = iv.is_verified(user.id)
        except iv.IdentityError as exc:
            raise bw.WalletError("UNAVAILABLE") from exc
        if not verified:
            raise bw.WalletError("VERIFY_FIRST")

    await _run(check)
    return user


VerifiedUser = Annotated[AuthUserDTO, Depends(verified_user)]


def _check_later(
    later: BackgroundTasks, pay: bw.Providers, user_id: UUID | None = None
) -> None:
    """After the answer is sent, so a slow provider never slows the page."""

    def check() -> None:
        with contextlib.suppress(bw.WalletError):
            bw.check_open_deposits(providers=pay, user_id=user_id)

    later.add_task(check)


@router.get("")
async def my_wallet(
    user: CurrentUser, pay: Pay, settings: Config, later: BackgroundTasks
) -> dict[str, Any]:
    _check_later(later, pay, user.id)
    out: dict[str, Any] = await _run(
        bw.overview,
        user.id,
        staff=user.role in STAFF,
        switch_on=settings.wallet_deposits_open,
        providers=pay,
    )
    return out


@router.post("/deposits")
async def create_deposit(
    body: DepositBody, user: VerifiedUser, settings: Config, pay: Pay
) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        bw.create_deposit,
        user.id,
        coin=body.coin,
        amount=body.amount,
        idempotency_key=body.idempotency_key,
        staff=user.role in STAFF,
        switch_on=settings.wallet_deposits_open,
        providers=pay,
        callback_url=f"{api_base(settings)}/broker-wallet/ipn",
        order_url=f"{api_base(settings)}/broker-wallet/binance",
        return_url=f"{(settings.public_app_url or SITE).rstrip('/')}/funds/deposit",
    )
    return out


@router.post("/withdrawals")
async def create_withdrawal(body: WithdrawalBody, user: VerifiedUser) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        bw.create_withdrawal,
        user.id,
        coin=body.coin,
        amount=body.amount,
        address=body.address,
        idempotency_key=body.idempotency_key,
    )
    return out


@router.get("/requests/{request_id}")
async def one_request(request_id: UUID, user: CurrentUser, pay: Pay) -> dict[str, Any]:
    out: dict[str, Any] = await _run(bw.get_request, user.id, request_id, providers=pay)
    return out


@router.post("/requests/{request_id}/cancel")
async def cancel_request(request_id: UUID, user: CurrentUser) -> dict[str, Any]:
    out: dict[str, Any] = await _run(
        bw.decide, request_id, status="cancelled", actor_id=user.id, own_only=True
    )
    return out


@router.post("/ipn")
async def provider_notification(
    request: Request,
    settings: Config,
    pay: Pay,
    x_nowpayments_sig: Annotated[str | None, Header(alias="x-nowpayments-sig")] = None,
) -> dict[str, Any]:
    """Public; the signature proves who sent it."""
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    if (
        pay.crypto is None
        or not isinstance(payload, dict)
        or not verify_ipn_signature(
            payload=payload,
            signature=x_nowpayments_sig or "",
            ipn_secret=_secret(settings.nowpayments_ipn_secret),
        )
    ):
        raise HTTPException(status_code=401, detail="Invalid signature")
    out: dict[str, Any] = await _run(bw.handle_notification, payload, providers=pay)
    return out


@router.post("/binance")
async def order_notification(request: Request, pay: Pay) -> dict[str, Any]:
    """Public, and trusted for nothing: the order is looked up at Binance."""
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    if pay.binance is not None and isinstance(payload, dict):
        await _run(bw.handle_order_notification, payload, providers=pay)
    return {"returnCode": "SUCCESS", "returnMessage": None}


@router.get("/desk")
async def finance_desk(
    _user: AdminUser, pay: Pay, settings: Config, later: BackgroundTasks
) -> dict[str, Any]:
    _check_later(later, pay)
    out: dict[str, Any] = await _run(bw.desk, switch_on=settings.wallet_deposits_open)
    out["provider_ready"] = pay.crypto is not None
    out["binance_ready"] = pay.binance is not None
    out["binance_keys"] = bool(_secret(settings.binance_pay_api_key))
    return out


@router.post("/desk/withdrawals/{request_id}")
async def decide_withdrawal(
    request_id: UUID, body: WithdrawalDecision, user: AdminUser
) -> dict[str, Any]:
    status = {"start": "processing", "sent": "completed", "reject": "rejected"}
    out: dict[str, Any] = await _run(
        bw.decide,
        request_id,
        status=status[body.action],
        actor_id=user.id,
        note=body.note,
        txid=body.txid,
    )
    return out


@router.post("/desk/deposits/{request_id}")
async def decide_deposit(
    request_id: UUID, body: DepositDecision, user: AdminUser
) -> dict[str, Any]:
    if body.action == "paid":
        paid: dict[str, Any] = await _run(
            bw.mark_paid,
            request_id,
            amount=body.amount,
            txid=body.txid,
            actor_id=user.id,
            owner=user.role == UserRole.OWNER.value,
            note=body.note,
        )
        return paid
    out: dict[str, Any] = await _run(
        bw.reject_deposit, request_id, actor_id=user.id, note=body.note
    )
    return out
