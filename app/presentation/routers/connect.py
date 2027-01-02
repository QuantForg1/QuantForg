"""QuantForg Connect API: linked MT5 accounts, journal, imports, prop companion."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.presentation.dependencies.auth import CurrentUser

router = APIRouter(prefix="/connect", tags=["connect"])

_EA_PATH = (
    Path(__file__).resolve().parents[3]
    / "mql5"
    / "QuantForgConnect"
    / "QuantForgConnect.mq5"
)
_LAST_SYNC: dict[str, float] = {}
MIN_SYNC_INTERVAL_S = 10.0


def _bad(exc: Exception, code: int = 400) -> HTTPException:
    return HTTPException(status_code=code, detail=str(exc))


# ------------------------------------------------------------------ EA side


@router.post("/sync")
async def connect_sync(
    request: Request,
    x_qf_key: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    """Called by the QuantForg Connect EA. Authenticated by the account key."""
    from app.application.services import qf_connect as qc

    key = (x_qf_key or "").strip()
    if not key and authorization and authorization.lower().startswith("bearer "):
        key = authorization[7:].strip()
    if not key:
        raise HTTPException(status_code=401, detail="Missing key")
    now = time.monotonic()
    last = _LAST_SYNC.get(key)
    if last is not None and now - last < MIN_SYNC_INTERVAL_S:
        raise HTTPException(
            status_code=429, detail="Too many syncs; wait a few seconds"
        )
    _LAST_SYNC[key] = now
    raw = await request.body()
    if len(raw) > 2_000_000:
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
        return await asyncio.to_thread(qc.sync, key, payload)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail="Unknown or revoked key") from exc
    except qc.ConnectError as exc:
        raise _bad(exc, 422) from exc


@router.get("/ea", response_class=PlainTextResponse)
async def connect_ea_source() -> PlainTextResponse:
    """The QuantForg Connect EA source (read-only; places no orders)."""
    try:
        text = _EA_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        raise HTTPException(status_code=404, detail="EA file not found") from exc
    return PlainTextResponse(
        text,
        headers={"Content-Disposition": 'attachment; filename="QuantForgConnect.mq5"'},
    )


# --------------------------------------------------------------- accounts


class AccountBody(BaseModel):
    label: str = Field(default="My MT5 account", max_length=60)


@router.get("/accounts")
async def connect_accounts(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    return {"accounts": await asyncio.to_thread(qc.list_accounts, str(user.id))}


@router.post("/accounts")
async def connect_create_account(
    body: AccountBody, user: CurrentUser
) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    try:
        return await asyncio.to_thread(
            qc.create_account, str(user.id), body.label, "ea"
        )
    except qc.ConnectError as exc:
        raise _bad(exc) from exc


@router.patch("/accounts/{account_id}")
async def connect_rename(
    account_id: str, body: AccountBody, user: CurrentUser
) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    try:
        await asyncio.to_thread(qc.rename_account, str(user.id), account_id, body.label)
    except qc.ConnectError as exc:
        raise _bad(exc, 404) from exc
    return {"ok": True}


@router.post("/accounts/{account_id}/rotate-key")
async def connect_rotate(account_id: str, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    try:
        key = await asyncio.to_thread(qc.rotate_key, str(user.id), account_id)
    except qc.ConnectError as exc:
        raise _bad(exc, 404) from exc
    return {"key": key}


@router.delete("/accounts/{account_id}")
async def connect_delete(account_id: str, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    raw = await asyncio.to_thread(qc._raw_account, account_id)
    if (
        raw
        and str(raw.get("user_id")) == str(user.id)
        and raw.get("source") == "direct"
    ):
        from app.application.services import broker_sync as bs

        await bs.unlink(raw)
    if (
        raw
        and str(raw.get("user_id")) == str(user.id)
        and raw.get("source") == "broker"
        and raw.get("sync_status") != qc.DISCONNECTED
    ):
        raise HTTPException(
            status_code=409, detail="Disconnect this account on the Broker page first."
        )
    try:
        await asyncio.to_thread(qc.delete_account, str(user.id), account_id)
    except qc.ConnectError as exc:
        raise _bad(exc, 404) from exc
    return {"ok": True}


# ---------------------------------------------------- direct (login) links


class DirectBody(BaseModel):
    label: str = Field(default="", max_length=60)
    login: str = Field(min_length=3, max_length=16)
    password: str = Field(min_length=4, max_length=64)
    server: str = Field(min_length=2, max_length=80)


@router.get("/direct/status")
async def direct_status(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import broker_sync as bs

    _ = user
    p = bs.provider()
    return {
        "available": bs.available(),
        "provider": p,
        "max_accounts": bs.MAX_DIRECT_SELF if p == "self" else bs.MAX_DIRECT_PER_USER,
        "reader_online": bs.reader_online() if p == "self" else None,
    }


@router.post("/direct")
async def direct_link(body: DirectBody, user: CurrentUser) -> dict[str, Any]:
    """Connect with login, password and server. The password is passed to the
    MT5 provider once and never stored or logged by QuantForg."""
    from app.application.services import broker_sync as bs

    try:
        account = await bs.link(
            str(user.id),
            label=body.label,
            login=body.login,
            password=body.password,
            server=body.server,
        )
    except bs.BrokerSyncError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.message) from exc
    from app.application.services import qf_connect as qc

    raw = await asyncio.to_thread(qc._raw_account, account["id"])
    if raw and raw.get("provider_ref"):
        task = asyncio.create_task(bs.sync_account(raw))
        _BG.add(task)
        task.add_done_callback(_BG.discard)
    return {"account": account}


_BG: set[asyncio.Task[Any]] = set()


# ------------------------------------------- QuantForg's own MT5 reader


@router.get("/reader/jobs")
async def reader_jobs(
    limit: int = 20, x_qf_reader: str | None = Header(default=None)
) -> dict[str, Any]:
    """Called by services/mt5_reader_agent on QuantForg's Windows machine."""
    from app.application.services import broker_sync as bs

    if not bs.reader_authorized(x_qf_reader):
        raise HTTPException(status_code=401, detail="Unknown reader")
    jobs = await asyncio.to_thread(bs.reader_jobs, limit)
    bs.READER_SEEN.update(at=datetime.now(UTC).isoformat(), jobs=len(jobs))
    return {"jobs": jobs, "interval_s": 60}


@router.post("/reader/report")
async def reader_report(
    request: Request, x_qf_reader: str | None = Header(default=None)
) -> dict[str, Any]:
    from app.application.services import broker_sync as bs

    if not bs.reader_authorized(x_qf_reader):
        raise HTTPException(status_code=401, detail="Unknown reader")
    raw = await request.body()
    if len(raw) > 8_000_000:
        raise HTTPException(status_code=413, detail="Report too large")
    try:
        body = json.loads(raw)
        status = await asyncio.to_thread(bs.apply_reader_report, body)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Unknown account") from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail="Bad report") from exc
    bs.READER_SEEN["reports"] = int(bs.READER_SEEN.get("reports") or 0) + 1
    return {"status": status}


@router.post("/accounts/{account_id}/resync")
async def direct_resync(account_id: str, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import broker_sync as bs, qf_connect as qc

    raw = await asyncio.to_thread(qc._raw_account, account_id)
    if (
        not raw
        or str(raw.get("user_id")) != str(user.id)
        or raw.get("source") != "direct"
    ):
        raise HTTPException(status_code=404, detail="Account not found")
    status = await bs.sync_account(raw)
    acc = await asyncio.to_thread(qc.get_account, str(user.id), account_id)
    return {"status": status, "account": acc}


@router.get("/accounts/{account_id}/equity")
async def connect_equity(account_id: str, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    if await asyncio.to_thread(qc.get_account, str(user.id), account_id) is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"points": await asyncio.to_thread(qc.snapshots, account_id)}


# ------------------------------------------------------------------ journal


@router.get("/trades")
async def connect_trades(
    user: CurrentUser, account_id: str | None = None, days: int = 365
) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    trades = await asyncio.to_thread(
        qc.list_trades, str(user.id), account_id=account_id, days=days
    )
    return {"trades": trades, "stats": qc.stats(trades)}


class TradeEdit(BaseModel):
    note: str | None = Field(default=None, max_length=1000)
    tags: list[str] | None = Field(default=None, max_length=8)


@router.patch("/trades/{trade_id}")
async def connect_trade_edit(
    trade_id: str, body: TradeEdit, user: CurrentUser
) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    try:
        await asyncio.to_thread(
            qc.update_trade, str(user.id), trade_id, note=body.note, tags=body.tags
        )
    except qc.ConnectError as exc:
        raise _bad(exc, 404) from exc
    return {"ok": True}


@router.post("/import")
async def connect_import(
    user: CurrentUser,
    file: UploadFile = File(...),
    account_id: str | None = Form(default=None),
    label: str | None = Form(default=None),
) -> dict[str, Any]:
    from app.application.services import qf_connect as qc
    from app.application.services.mt5_statement import MAX_BYTES, StatementError

    data = await file.read(MAX_BYTES + 1)
    try:
        return await asyncio.to_thread(
            qc.import_statement,
            str(user.id),
            data,
            file.filename or "",
            account_id=account_id or None,
            label=(label or "")[:60],
        )
    except (StatementError, qc.ConnectError) as exc:
        raise _bad(exc, 422) from exc


class CoachBody(BaseModel):
    account_id: str | None = None
    days: int = Field(default=90, ge=7, le=365)


@router.post("/coach")
async def connect_coach(body: CoachBody, user: CurrentUser) -> dict[str, Any]:
    """QuantForg AI reviews the customer's own closed trades."""
    from app.application.services import market_assistant as ma, qf_connect as qc
    from app.presentation.routers.intelligence import (
        _assistant_http_error,
        _ensure_assistant_access,
    )
    from core.config.settings import get_settings

    trades = await asyncio.to_thread(
        qc.list_trades,
        str(user.id),
        account_id=body.account_id,
        days=body.days,
        limit=150,
    )
    if len(trades) < 5:
        raise HTTPException(
            status_code=400, detail="At least 5 closed trades are needed for a review."
        )
    try:
        await _ensure_assistant_access(user)
        ma.check_rate_limit(str(user.id))
    except ma.AssistantError as exc:
        raise _assistant_http_error(exc) from exc

    def hold(t: dict[str, Any]) -> float:
        a = datetime.fromisoformat(str(t["open_time"]))
        b = datetime.fromisoformat(str(t["close_time"]))
        return round((b - a).total_seconds() / 60, 1)

    rows = [
        {
            "opened": t["open_time"][:16],
            "symbol": t["symbol"],
            "side": t["side"],
            "lots": t["volume"],
            "net": t["net"],
            "hold_min": hold(t),
            "had_sl": t["sl"] is not None,
        }
        for t in reversed(trades)
    ]
    message = (
        "Act as my trading coach. Review my own closed trades (JSON, oldest first, "
        "times are broker server time, net includes commission and swap). Find what "
        "repeats: best and worst symbols, sessions and weekdays, holding times, "
        "trades without a stop, losses bigger than wins, lot size changes after "
        "losses (revenge trading), overtrading. Give '### What works', '### What "
        "costs you money' and '### Three rules for next week' with numbers from the "
        "data only. Trades: " + json.dumps(rows, separators=(",", ":"))
    )
    try:
        out = await ma.chat(
            client=ma.assistant_client(get_settings()),
            history=[],
            message=message,
            images=[],
            snapshot={"generated_at_utc": datetime.now(UTC).isoformat()},
        )
    except ma.AssistantError as exc:
        raise _assistant_http_error(exc) from exc
    return {"review": out["answer"], "trades_reviewed": len(rows)}


# --------------------------------------------------------------------- prop


@router.get("/prop/presets")
async def prop_presets() -> dict[str, Any]:
    from app.application.services.prop_companion import PRESETS

    return {"presets": PRESETS}


@router.get("/prop")
async def prop_list(user: CurrentUser) -> dict[str, Any]:
    from app.application.services import prop_companion as pc

    return {"challenges": await asyncio.to_thread(pc.status_for_user, str(user.id))}


@router.post("/prop")
async def prop_create(body: dict[str, Any], user: CurrentUser) -> dict[str, Any]:
    from app.application.services import prop_companion as pc

    try:
        return await asyncio.to_thread(pc.create_challenge, str(user.id), body)
    except pc.PropError as exc:
        raise _bad(exc, 422) from exc


@router.delete("/prop/{challenge_id}")
async def prop_delete(challenge_id: str, user: CurrentUser) -> dict[str, Any]:
    from app.application.services import prop_companion as pc

    await asyncio.to_thread(pc.delete_challenge, str(user.id), challenge_id)
    return {"ok": True}
