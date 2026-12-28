"""Copy trading API: customer accounts, the Copy EA endpoints and owner control."""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.application.services import copy_trading as ct
from app.domain.enums.user import UserRole
from app.presentation.dependencies.auth import CurrentUser, require_roles

router = APIRouter(prefix="/copy", tags=["copy-trading"])
Owner = Annotated[AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))]

_EA_PATH = (
    Path(__file__).resolve().parents[3] / "mql5" / "QuantForgCopy" / "QuantForgCopy.mq5"
)
_LAST_POLL: dict[str, float] = {}
MIN_POLL_INTERVAL_S = 2.0


def _bad(exc: Exception, code: int = 400) -> HTTPException:
    return HTTPException(status_code=code, detail=str(exc))


def _key(x_qf_copy: str | None, authorization: str | None) -> str:
    key = (x_qf_copy or "").strip()
    if not key and authorization and authorization.lower().startswith("bearer "):
        key = authorization[7:].strip()
    if not key:
        raise HTTPException(status_code=401, detail="Missing key")
    return key


# ------------------------------------------------------------------ EA side


@router.post("/ea/poll")
async def ea_poll(
    request: Request,
    format: str = "json",
    x_qf_copy: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> Any:
    """Called by the QuantForg Copy EA every few seconds."""
    key = _key(x_qf_copy, authorization)
    now = time.monotonic()
    last = _LAST_POLL.get(key)
    if last is not None and now - last < MIN_POLL_INTERVAL_S:
        raise HTTPException(status_code=429, detail="Polling too fast")
    _LAST_POLL[key] = now
    raw = await request.body()
    if len(raw) > 20_000:
        raise HTTPException(status_code=413, detail="Payload too large")
    try:
        payload = json.loads(
            raw.decode("utf-8", errors="replace").rstrip("\x00") or "{}"
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Body must be JSON") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Body must be a JSON object")
    try:
        result = await asyncio.to_thread(ct.ea_poll, key, payload)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail="Unknown or revoked key") from exc
    if format == "lines":
        return PlainTextResponse(ct.render_lines(result))
    return result


@router.post("/ea/report")
async def ea_report(
    request: Request,
    x_qf_copy: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    key = _key(x_qf_copy, authorization)
    raw = await request.body()
    if len(raw) > 20_000:
        raise HTTPException(status_code=413, detail="Payload too large")
    body = raw.decode("utf-8", errors="replace").rstrip("\x00")
    try:
        saved = await asyncio.to_thread(ct.ea_report, key, body)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail="Unknown or revoked key") from exc
    return {"saved": saved}


@router.get("/ea", response_class=PlainTextResponse)
async def ea_source() -> PlainTextResponse:
    """The QuantForg Copy EA source (.mq5)."""
    try:
        text = _EA_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        raise HTTPException(status_code=404, detail="EA file not found") from exc
    return PlainTextResponse(
        text,
        headers={"Content-Disposition": 'attachment; filename="QuantForgCopy.mq5"'},
    )


# ----------------------------------------------------------------- customer


class FollowerIn(BaseModel):
    label: str = Field(default="My MT5 account", max_length=60)


class FollowerEdit(BaseModel):
    label: str | None = Field(default=None, max_length=60)
    enabled: bool | None = None
    risk_pct: float | None = None
    max_lot: float | None = None
    daily_loss_pct: float | None = None


class PhraseIn(BaseModel):
    confirmation_phrase: str = Field(default="", max_length=80)


@router.get("/status")
async def status(user: CurrentUser) -> dict[str, Any]:
    uid = str(user.id)
    followers = await asyncio.to_thread(ct.followers_with_state, uid)
    ctl = await asyncio.to_thread(ct.control)
    signals = await asyncio.to_thread(ct.recent_signals, include_test=False, limit=20)
    return {
        "copy_enabled": ctl["enabled"],
        "live_open": ctl["live_enabled"],
        "followers": followers,
        "signals": signals,
        "confirmation_phrase": ct.CONFIRM_PHRASE,
        "limits": {
            "risk_pct": [ct.MIN_RISK_PCT, ct.MAX_RISK_PCT],
            "daily_loss_pct": [1, ct.MAX_DAILY_LOSS_PCT],
            "max_lot": [0.01, ct.MAX_LOT_CAP],
            "max_accounts": ct.MAX_FOLLOWERS_PER_USER,
        },
    }


@router.post("/followers")
async def create_follower(body: FollowerIn, user: CurrentUser) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(ct.create_follower, str(user.id), body.label)
    except ct.CopyError as exc:
        raise _bad(exc) from exc


@router.patch("/followers/{follower_id}")
async def edit_follower(
    follower_id: str, body: FollowerEdit, user: CurrentUser
) -> dict[str, Any]:
    try:
        f = await asyncio.to_thread(
            lambda: ct.update_follower(
                str(user.id),
                follower_id,
                label=body.label,
                enabled=body.enabled,
                risk_pct=body.risk_pct,
                max_lot=body.max_lot,
                daily_loss_pct=body.daily_loss_pct,
            )
        )
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"follower": f}


@router.post("/followers/{follower_id}/live")
async def allow_live(
    follower_id: str, body: PhraseIn, user: CurrentUser
) -> dict[str, Any]:
    try:
        f = await asyncio.to_thread(
            ct.acknowledge_live, str(user.id), follower_id, body.confirmation_phrase
        )
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"follower": f}


@router.delete("/followers/{follower_id}/live")
async def stop_live(follower_id: str, user: CurrentUser) -> dict[str, Any]:
    try:
        f = await asyncio.to_thread(ct.revoke_live, str(user.id), follower_id)
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"follower": f}


@router.post("/followers/{follower_id}/rotate-key")
async def rotate(follower_id: str, user: CurrentUser) -> dict[str, Any]:
    try:
        key = await asyncio.to_thread(ct.rotate_key, str(user.id), follower_id)
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"key": key}


@router.delete("/followers/{follower_id}")
async def remove(follower_id: str, user: CurrentUser) -> dict[str, Any]:
    try:
        await asyncio.to_thread(ct.delete_follower, str(user.id), follower_id)
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"ok": True}


@router.get("/executions")
async def history(user: CurrentUser, limit: int = 100) -> dict[str, Any]:
    rows = await asyncio.to_thread(ct.executions, str(user.id), max(1, min(limit, 300)))
    return {"executions": rows}


# -------------------------------------------------------------------- owner


class ControlIn(BaseModel):
    enabled: bool | None = None
    live_enabled: bool | None = None
    confirmation_phrase: str = Field(default="", max_length=80)


class TestSignalIn(BaseModel):
    side: str = Field(pattern="^(BUY|SELL|buy|sell)$")
    entry: float = Field(gt=0)
    sl: float = Field(gt=0)
    tp: float = Field(gt=0)


@router.get("/admin/overview")
async def admin_overview(_: Owner) -> dict[str, Any]:
    return await asyncio.to_thread(ct.overview)


@router.post("/admin/control")
async def admin_control(body: ControlIn, user: Owner) -> dict[str, Any]:
    try:
        ctl = await asyncio.to_thread(
            lambda: ct.set_control(
                actor=str(user.id),
                enabled=body.enabled,
                live_enabled=body.live_enabled,
                confirmation_phrase=body.confirmation_phrase,
            )
        )
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"control": ctl}


@router.post("/admin/test-signal")
async def admin_test_signal(body: TestSignalIn, _: Owner) -> dict[str, Any]:
    try:
        sig = await asyncio.to_thread(
            lambda: ct.publish_test_signal(
                side=body.side, entry=body.entry, sl=body.sl, tp=body.tp
            )
        )
    except ct.CopyError as exc:
        raise _bad(exc) from exc
    return {"signal": sig}


@router.post("/admin/signals/{signal_id}/close")
async def admin_close_signal(signal_id: str, _: Owner) -> dict[str, Any]:
    ok = await asyncio.to_thread(ct.close_signal, signal_id, "owner_closed")
    if not ok:
        raise HTTPException(status_code=404, detail="No open signal with that id")
    return {"ok": True}
