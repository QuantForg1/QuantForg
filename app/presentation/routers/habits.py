"""Discipline score, trading plan, streaks, badges and trading reports."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.presentation.dependencies.auth import CurrentUser

router = APIRouter(prefix="/habits", tags=["habits"])

_LAST_PREVIEW: dict[str, float] = {}


@router.get("")
async def habits_overview(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import trader_habits as th

    return await asyncio.to_thread(th.overview, str(user.id))


class PlanBody(BaseModel):
    max_risk_pct: float = Field(ge=0.1, le=10)
    max_trades_per_day: int = Field(ge=1, le=50)
    daily_stop_pct: float = Field(ge=0.5, le=20)
    require_sl: bool = True
    cooldown_min: int = Field(ge=0, le=240)


@router.put("/plan")
async def save_plan(body: PlanBody, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import trader_habits as th

    try:
        await asyncio.to_thread(th.save_plan, str(user.id), body.model_dump())
    except th.PlanError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return await asyncio.to_thread(th.overview, str(user.id))


class PrefsBody(BaseModel):
    daily: bool | None = None
    weekly: bool | None = None
    language: str | None = None
    hour: int | None = Field(default=None, ge=0, le=23)


@router.get("/report-prefs")
async def report_prefs(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import trader_reports as tr

    prefs = await asyncio.to_thread(tr.get_prefs, str(user.id))
    return dict(prefs, languages=tr.LANGUAGES)


@router.put("/report-prefs")
async def save_report_prefs(body: PrefsBody, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import trader_reports as tr

    try:
        prefs = await asyncio.to_thread(
            tr.save_prefs, str(user.id), body.model_dump(exclude_none=True)
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return dict(prefs, languages=tr.LANGUAGES)


@router.get("/reports")
async def reports(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import trader_reports as tr

    return {"reports": await asyncio.to_thread(tr.list_reports, str(user.id))}


@router.post("/reports/{kind}")
async def preview_report(kind: str, user: CurrentUser) -> dict[str, Any]:
    """Build today's or this week's report now (shown in the app, not sent)."""
    from app.application.services import trader_reports as tr

    if kind not in ("daily", "weekly"):
        raise HTTPException(status_code=404, detail="Unknown report")
    key = f"{user.id}:{kind}"
    if time.monotonic() - _LAST_PREVIEW.get(key, 0) < 30:
        raise HTTPException(status_code=429, detail="Please wait a moment.")
    _LAST_PREVIEW[key] = time.monotonic()
    report = await tr.generate(str(user.id), kind, send=False)
    return {"report": report}
