"""Notification Center REST API."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query

from app.application.dto.platform import UpdateNotificationPreferenceCommand
from app.domain.enums.platform import NotificationCategory
from app.presentation.dependencies.auth import CurrentUser
from app.presentation.dependencies.platform import PlatformSvc
from app.presentation.dto_mapping import dto_to_dict
from app.presentation.schemas.platform import (
    NotificationPreferenceResponse,
    NotificationResponse,
    UpdateNotificationPreferenceRequest,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/preferences", response_model=list[NotificationPreferenceResponse])
async def list_preferences(
    user: CurrentUser, platform: PlatformSvc
) -> list[NotificationPreferenceResponse]:
    items = await platform.list_notification_preferences.execute(user_id=user.id)
    return [NotificationPreferenceResponse(**dto_to_dict(i)) for i in items]


@router.patch(
    "/preferences/{category}",
    response_model=NotificationPreferenceResponse,
)
async def update_preference(
    category: NotificationCategory,
    body: UpdateNotificationPreferenceRequest,
    user: CurrentUser,
    platform: PlatformSvc,
) -> NotificationPreferenceResponse:
    dto = await platform.update_notification_preference.execute(
        UpdateNotificationPreferenceCommand(
            user_id=user.id,
            category=category,
            in_app=body.in_app,
            email=body.email,
        )
    )
    return NotificationPreferenceResponse(**dto_to_dict(dto))


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    user: CurrentUser,
    platform: PlatformSvc,
    unread_only: bool = Query(default=False),
) -> list[NotificationResponse]:
    items = await platform.list_notifications.execute(
        user_id=user.id, unread_only=unread_only
    )
    return [NotificationResponse(**dto_to_dict(i)) for i in items]


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: UUID, user: CurrentUser, platform: PlatformSvc
) -> NotificationResponse:
    dto = await platform.mark_notification_read.execute(
        user_id=user.id, notification_id=notification_id
    )
    return NotificationResponse(**dto_to_dict(dto))


# -- Telegram trade alerts (customer) ----------------------------------------


@router.get("/telegram")
async def telegram_status(user: CurrentUser) -> dict[str, object]:
    import asyncio

    from app.application.services import customer_telegram as ct

    return await asyncio.to_thread(ct.status, str(user.id))


@router.post("/telegram/link")
async def telegram_link(user: CurrentUser) -> dict[str, object]:
    """One-time link that opens the QuantForg bot (valid 30 minutes)."""
    import asyncio

    from fastapi import HTTPException

    from app.application.services import customer_telegram as ct

    name = await asyncio.to_thread(ct.bot_username)
    if not name:
        raise HTTPException(
            status_code=503, detail="Telegram alerts are not available right now."
        )
    code = await asyncio.to_thread(ct.create_link_code, str(user.id))
    return {"url": f"https://t.me/{name}?start={code}", "expires_in_minutes": 30}


@router.post("/telegram/enabled")
async def telegram_enabled(
    user: CurrentUser, enabled: bool = True
) -> dict[str, object]:
    import asyncio

    from app.application.services import customer_telegram as ct

    await asyncio.to_thread(ct.set_enabled, str(user.id), enabled)
    return await asyncio.to_thread(ct.status, str(user.id))


@router.delete("/telegram")
async def telegram_unlink(user: CurrentUser) -> dict[str, object]:
    import asyncio

    from app.application.services import customer_telegram as ct

    await asyncio.to_thread(ct.unlink, str(user.id))
    return await asyncio.to_thread(ct.status, str(user.id))


@router.get("/weekly-email/unsubscribe")
async def weekly_email_unsubscribe(u: str, t: str) -> object:
    """One-click unsubscribe from the weekly email (signed link, no login)."""
    import asyncio

    from fastapi.responses import HTMLResponse

    from app.application.services import weekly_email as we

    if not we.verify_unsubscribe(u, t):
        return HTMLResponse("<p>This link is not valid.</p>", status_code=400)
    await asyncio.to_thread(we.unsubscribe, u)
    return HTMLResponse(
        "<div style='font-family:Arial;padding:24px'><h2>Unsubscribed</h2>"
        "<p>You will not receive the QuantForg weekly email any more.</p></div>"
    )


# -- Web Push (phone / desktop notifications) --------------------------------


@router.get("/push")
async def push_status(user: CurrentUser) -> dict[str, object]:
    import asyncio

    from app.application.services import web_push_service as wp

    return {
        "public_key": await asyncio.to_thread(wp.public_key),
        "devices": await asyncio.to_thread(wp.count_for, str(user.id)),
    }


@router.post("/push/subscribe")
async def push_subscribe(
    body: dict[str, object], user: CurrentUser
) -> dict[str, object]:
    import asyncio

    from fastapi import HTTPException

    from app.application.services import web_push_service as wp

    try:
        await asyncio.to_thread(wp.subscribe, str(user.id), body)
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail="This browser subscription is not valid."
        ) from exc
    return {"devices": await asyncio.to_thread(wp.count_for, str(user.id))}


@router.post("/push/unsubscribe")
async def push_unsubscribe(
    body: dict[str, object], user: CurrentUser
) -> dict[str, object]:
    import asyncio

    from app.application.services import web_push_service as wp

    await asyncio.to_thread(
        wp.unsubscribe, str(user.id), str(body.get("endpoint") or "")
    )
    return {"devices": await asyncio.to_thread(wp.count_for, str(user.id))}


@router.post("/push/test")
async def push_test(user: CurrentUser) -> dict[str, object]:
    import asyncio

    from app.application.services import web_push_service as wp

    sent = await asyncio.to_thread(
        wp.push_to_user,
        str(user.id),
        "QuantForg notifications are on",
        "You will get trade alerts, price alerts and the morning brief here.",
        "/notifications",
    )
    return {"sent": sent}


# --- High-impact news alerts (phone + Telegram), off until the customer turns them on.


@router.get("/news-alerts")
async def news_alert_prefs(user: CurrentUser) -> dict[str, object]:
    import asyncio

    from app.application.services.news_alerts import get_prefs

    return await asyncio.to_thread(get_prefs, str(user.id))


@router.put("/news-alerts")
async def update_news_alert_prefs(
    user: CurrentUser, body: dict[str, object]
) -> dict[str, object]:
    import asyncio

    from fastapi import HTTPException

    from app.application.services.news_alerts import set_prefs

    raw_minutes = body.get("minutes_before", 15)
    raw_cur = body.get("currencies")
    try:
        minutes = int(raw_minutes) if isinstance(raw_minutes, (int, float, str)) else 15
        return await asyncio.to_thread(
            set_prefs,
            str(user.id),
            enabled=bool(body.get("enabled")),
            minutes_before=minutes,
            currencies=[str(c) for c in raw_cur] if isinstance(raw_cur, list) else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# --- Trading session reminders (phone + Telegram), off until turned on.


@router.get("/session-alerts")
async def session_alert_prefs(user: CurrentUser) -> dict[str, object]:
    import asyncio

    from app.application.services.session_alerts import get_prefs

    return await asyncio.to_thread(get_prefs, str(user.id))


@router.put("/session-alerts")
async def update_session_alert_prefs(
    user: CurrentUser, body: dict[str, object]
) -> dict[str, object]:
    import asyncio

    from fastapi import HTTPException

    from app.application.services.session_alerts import set_prefs

    raw_minutes = body.get("minutes_before", 15)
    raw_sessions = body.get("sessions")
    try:
        minutes = int(raw_minutes) if isinstance(raw_minutes, (int, float, str)) else 15
        return await asyncio.to_thread(
            set_prefs,
            str(user.id),
            enabled=bool(body.get("enabled")),
            sessions=(
                [str(s) for s in raw_sessions] if isinstance(raw_sessions, list) else []
            ),
            minutes_before=minutes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
