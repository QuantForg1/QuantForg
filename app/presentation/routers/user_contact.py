"""The signed-in user's own contact details."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.application.services import user_contact
from app.presentation.dependencies.auth import CurrentUser

router = APIRouter(prefix="/me", tags=["profile"])


class ContactBody(BaseModel):
    phone: str | None = Field(default=None, max_length=32)
    country_code: str | None = Field(default=None, max_length=2)
    region: str | None = Field(default=None, max_length=160)
    city: str | None = Field(default=None, max_length=160)
    address_line1: str | None = Field(default=None, max_length=160)
    address_line2: str | None = Field(default=None, max_length=160)
    postal_code: str | None = Field(default=None, max_length=16)


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail={"code": "store_unavailable", "message": "Try again shortly."},
    )


@router.get("/contact")
async def get_contact(user: CurrentUser) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(user_contact.get, user.id)
    except Exception as exc:
        raise _unavailable() from exc


@router.put("/contact")
async def put_contact(body: ContactBody, user: CurrentUser) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(user_contact.save, user.id, body.model_dump())
    except user_contact.ContactError as exc:
        raise HTTPException(
            status_code=422, detail={"code": "invalid_contact", "message": str(exc)}
        ) from exc
    except Exception as exc:
        raise _unavailable() from exc
