"""Growth features: demo trial, affiliates, Telegram mini app."""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.domain.enums.user import UserRole
from app.presentation.dependencies.auth import CurrentUser, require_roles

router = APIRouter(prefix="/growth", tags=["growth"])

OwnerAdmin = Annotated[
    AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))
]

# --------------------------------------------------------------- demo trial


@router.get("/demo-trial")
async def demo_trial_status(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import demo_trial as dt

    return await asyncio.to_thread(dt.status, str(user.id))


def _client_ip(request: Request) -> str | None:
    # Railway's edge overwrites X-Real-IP, so a client cannot forge it.
    ip = (request.headers.get("x-real-ip") or "").strip()
    if ip:
        return ip[:64]
    xff = [p.strip() for p in (request.headers.get("x-forwarded-for") or "").split(",")]
    xff = [p for p in xff if p]
    if xff:
        return xff[-1][:64]
    return request.client.host if request.client else None


@router.post("/demo-trial/start")
async def demo_trial_start(request: Request, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import demo_trial as dt

    try:
        out = await asyncio.to_thread(dt.start, str(user.id), ip=_client_ip(request))
    except dt.TrialError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if out.get("expires_at"):
        from datetime import datetime

        from app.application.services.lifecycle_email import send_trial_started

        send_trial_started(str(user.id), datetime.fromisoformat(out["expires_at"]))
    return out


# ------------------------------------------------------------- activation


class GoalBody(BaseModel):
    goal: str = Field(min_length=2, max_length=16)


@router.get("/onboarding")
async def onboarding_status(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import activation as act

    return await asyncio.to_thread(act.status, str(user.id))


@router.put("/onboarding")
async def onboarding_goal(body: GoalBody, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import activation as act

    try:
        return await asyncio.to_thread(act.set_goal, str(user.id), body.goal)
    except act.ActivationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/onboarding/prop-tool")
async def onboarding_prop_tool(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import activation as act

    await asyncio.to_thread(act.mark_prop_tool, str(user.id))
    return {"ok": True}


@router.post("/onboarding/seen")
async def onboarding_seen(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import activation as act

    await asyncio.to_thread(act.mark_welcomed, str(user.id))
    return {"ok": True}


@router.get("/admin/trials")
async def admin_trials(_: OwnerAdmin) -> dict[str, Any]:
    from app.application.services import demo_trial as dt

    rows = await asyncio.to_thread(dt.admin_list)
    return {"days": dt.TRIAL_DAYS, "trials": rows}


@router.get("/admin/funnel")
async def activation_funnel(_: OwnerAdmin, days: int = 30) -> dict[str, Any]:
    from app.application.services import activation as act

    try:
        return await asyncio.to_thread(act.funnel, days)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Funnel data unavailable") from exc


# --------------------------------------------------------------- affiliates


@router.get("/affiliate")
async def affiliate_dashboard(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import affiliates as af

    return await asyncio.to_thread(af.dashboard, str(user.id))


class AffiliateJoin(BaseModel):
    payout_method: str
    payout_destination: str = Field(min_length=3, max_length=200)


@router.post("/affiliate/join")
async def affiliate_join(body: AffiliateJoin, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import affiliates as af

    try:
        return await asyncio.to_thread(
            af.join, str(user.id), body.payout_method, body.payout_destination
        )
    except af.AffiliateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/affiliate/payout")
async def affiliate_payout(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import affiliates as af

    try:
        return await asyncio.to_thread(af.request_payout, str(user.id))
    except af.AffiliateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/affiliate/admin")
async def affiliate_admin(_: OwnerAdmin) -> dict[str, Any]:
    from app.application.services import affiliates as af

    return await asyncio.to_thread(af.admin_overview)


class AffiliateAccountUpdate(BaseModel):
    tier: str = "affiliate"
    custom_rate_pct: float | None = Field(default=None, ge=0, le=60)
    status: str = "active"


@router.post("/affiliate/admin/accounts/{user_id}")
async def affiliate_admin_account(
    user_id: str, body: AffiliateAccountUpdate, _: OwnerAdmin
) -> dict[str, Any]:
    from app.application.services import affiliates as af

    try:
        await asyncio.to_thread(
            af.admin_set_account,
            user_id,
            tier=body.tier,
            custom_rate_pct=body.custom_rate_pct,
            status=body.status,
        )
    except af.AffiliateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"ok": True}


class PayoutDecision(BaseModel):
    status: str
    note: str | None = Field(default=None, max_length=300)


@router.post("/affiliate/admin/payouts/{payout_id}")
async def affiliate_admin_payout(
    payout_id: str, body: PayoutDecision, _: OwnerAdmin
) -> dict[str, Any]:
    from app.application.services import affiliates as af

    try:
        await asyncio.to_thread(af.admin_set_payout, payout_id, body.status, body.note)
    except af.AffiliateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"ok": True}


# -------------------------------------------------------- telegram mini app


class TgSession(BaseModel):
    init_data: str = Field(min_length=10, max_length=8000)


@router.post("/telegram/session")
async def telegram_session(body: TgSession) -> dict[str, Any]:
    from app.application.services import telegram_webapp as tw

    token = tw.bot_token()
    if not token:
        raise HTTPException(status_code=503, detail="Telegram is not configured")
    try:
        tg_user = tw.verify_init_data(body.init_data, token)
    except tw.WebAppAuthError as exc:
        raise HTTPException(
            status_code=401, detail="Open the mini app from Telegram"
        ) from exc
    user_id = await asyncio.to_thread(tw.linked_user, int(tg_user["id"]))
    first = str(tg_user.get("first_name") or "")[:40]
    if user_id is None:
        return {"linked": False, "first_name": first}
    return {
        "linked": True,
        "first_name": first,
        "session": tw.sign_session(user_id, int(tg_user["id"]), token),
    }


@router.get("/telegram/summary")
async def telegram_summary(
    x_qf_tg: str | None = Header(default=None),
) -> dict[str, Any]:
    from app.application.services import telegram_webapp as tw

    token = tw.bot_token()
    try:
        user_id = tw.verify_session(x_qf_tg or "", token)
    except (tw.WebAppAuthError, ValueError) as exc:
        raise HTTPException(
            status_code=401, detail="Session expired; reopen the mini app"
        ) from exc
    return await asyncio.to_thread(tw.summary, user_id)
