"""Identity verification API.

GET  /identity           my verification, looked up again while it is open
POST /identity/session   start or continue the check, returns Didit's page
POST /identity/webhook   Didit says "look again"
GET  /identity/desk      everyone's results (owner/admin)
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel

from app.application.dto.auth import AuthUserDTO
from app.application.services import identity_verification as iv
from app.domain.enums.user import UserRole
from app.domain.identity.didit import DiditClient, signed_by_didit
from app.presentation.dependencies.auth import CurrentUser, require_roles
from core.config.settings import Settings, get_settings
from core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/identity", tags=["identity"])

AdminUser = Annotated[
    AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))
]
Config = Annotated[Settings, Depends(get_settings)]
SITE = "https://www.quantforg.com"


class StartBody(BaseModel):
    consent: bool


def identity_provider(settings: Config) -> iv.Provider | None:
    secret = settings.didit_api_key
    key = secret.get_secret_value().strip() if secret else ""
    workflow = (settings.didit_workflow_id or "").strip()
    return DiditClient(api_key=key, workflow_id=workflow) if key and workflow else None


Didit = Annotated[iv.Provider | None, Depends(identity_provider)]


async def _run(call: Callable[..., Any], *a: Any, **k: Any) -> Any:
    try:
        return await asyncio.to_thread(call, *a, **k)
    except iv.IdentityError as exc:
        raise HTTPException(
            status_code=exc.status,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.get("")
async def my_identity(user: CurrentUser, didit: Didit) -> dict[str, Any]:
    out: dict[str, Any] = await _run(iv.overview, user.id, provider=didit)
    return out


@router.post("/session")
async def start_check(
    body: StartBody, user: CurrentUser, didit: Didit, settings: Config
) -> dict[str, Any]:
    site = (settings.public_app_url or SITE).rstrip("/")
    out: dict[str, Any] = await _run(
        iv.start,
        user.id,
        consent=body.consent,
        provider=didit,
        return_url=f"{site}/verification",
    )
    return out


@router.post("/webhook")
async def provider_notification(
    request: Request, didit: Didit, settings: Config
) -> dict[str, bool]:
    """Signed by Didit when the secret is set. Even then the message only says
    "look again": the result itself is read from Didit's API."""
    raw = await request.body()
    secret = settings.didit_webhook_secret
    key = secret.get_secret_value().strip() if secret else ""
    if key and not signed_by_didit(raw, request.headers, key):
        logger.warning("identity_webhook_bad_signature")
        raise HTTPException(status_code=401, detail="Invalid signature")
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    if didit is not None and isinstance(payload, dict):
        await _run(iv.handle_notification, payload, provider=didit)
    return {"ok": True}


@router.get("/desk")
async def identity_desk(
    _user: AdminUser, didit: Didit, later: BackgroundTasks
) -> dict[str, Any]:
    if didit is not None:

        def check() -> None:
            with contextlib.suppress(iv.IdentityError):
                iv.check_open(provider=didit)

        later.add_task(check)
    out: dict[str, Any] = await _run(iv.desk, provider=didit)
    return out
