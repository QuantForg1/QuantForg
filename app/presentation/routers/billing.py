"""Customer billing API + NOWPayments LIVE IPN webhook."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.application.services import plan_payment
from app.application.services.billing_service import BillingService
from app.application.services.broker_wallet import METHODS
from app.domain.enums.user import UserRole
from app.domain.exceptions.base import (
    DomainError,
    ServiceUnavailableError,
    ValidationError,
)
from app.domain.identity.designated_owner import is_designated_owner_email
from app.presentation.dependencies.auth import CurrentUser, require_roles
from app.presentation.routers.broker_wallet import SITE, Pay, api_base
from core.config.settings import Settings, get_settings
from core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/billing", tags=["billing"])


def get_billing_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BillingService:
    return BillingService(settings)


BillingSvc = Annotated[BillingService, Depends(get_billing_service)]
OwnerAdminUser = Annotated[
    AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))
]


class CheckoutRequest(BaseModel):
    plan_id: str = Field(min_length=3, max_length=40)
    pay_currency: str | None = Field(default=None, max_length=32)
    # Set by the payment page: a coin id or "binance_pay".
    method: str | None = Field(default=None, max_length=32)
    success_url: str | None = Field(default=None, max_length=500)
    cancel_url: str | None = Field(default=None, max_length=500)


class PlanOverrideRequest(BaseModel):
    active: bool | None = None
    monthly_price_usd: float | None = None
    annual_price_usd: float | None = None
    billing_interval: str | None = Field(default=None, max_length=16)
    trial_days: int | None = Field(default=None, ge=0, le=90)
    positioning: str | None = Field(default=None, max_length=500)
    entitlements: list[str] | None = None
    grace_period_days: int | None = Field(default=None, ge=0, le=30)


class AdminAssignPlanRequest(BaseModel):
    user_id: UUID
    plan_id: str = Field(min_length=3, max_length=40)
    days: int = Field(default=30, ge=1, le=3650)
    reason: str = Field(min_length=3, max_length=500)


@router.get("/plans")
async def billing_plans(svc: BillingSvc) -> dict[str, Any]:
    return await svc.list_plans_with_overrides()


@router.get("/provider")
async def billing_provider(svc: BillingSvc, pay: Pay) -> dict[str, Any]:
    from app.application.services.billing_service import billing_provider_status

    return {
        **billing_provider_status(svc.settings),
        "methods": [{"id": m, "ready": pay.ready(m)} for m in METHODS],
        "coins": plan_payment.coins(),
    }


@router.get("/payments/{order_code}")
async def plan_payment_one(
    order_code: str, user: CurrentUser, svc: BillingSvc, pay: Pay
) -> dict[str, Any]:
    return await plan_payment.payment_status(
        svc, order_code=order_code, user_id=user.id, providers=pay
    )


@router.post("/binance")
async def plan_binance_call(
    request: Request, svc: BillingSvc, pay: Pay
) -> dict[str, Any]:
    """Public, and trusted for nothing: the order is looked up at Binance."""
    try:
        payload = await request.json()
    except Exception as exc:
        raise ValidationError("Invalid JSON", code="INVALID_JSON") from exc
    if pay.binance is not None and isinstance(payload, dict):
        await plan_payment.handle_binance_call(svc, payload, providers=pay)
    return {"returnCode": "SUCCESS", "returnMessage": None}


@router.get("/currencies")
async def billing_currencies(svc: BillingSvc) -> dict[str, Any]:
    return svc.list_currencies()


@router.get("/me")
async def billing_me(user: CurrentUser, svc: BillingSvc) -> dict[str, Any]:
    return await svc.get_customer_billing(user_id=user.id)


@router.get("/invoices/{order_code}")
async def billing_invoice(
    order_code: str,
    user: CurrentUser,
    svc: BillingSvc,
) -> dict[str, Any]:
    return await svc.get_invoice(user_id=user.id, order_code=order_code)


@router.post("/trial/start", status_code=status.HTTP_201_CREATED)
async def billing_start_trial(
    request: Request,
    user: CurrentUser,
    svc: BillingSvc,
) -> dict[str, Any]:
    ip = ""
    if request.client and request.client.host:
        ip = request.client.host
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip = forwarded.split(",", 1)[0].strip() or ip
    email = str(getattr(user, "email", "") or "")
    verified = str(getattr(user, "status", "") or "").lower() == "active"
    ua = (request.headers.get("user-agent") or "")[:80]
    fingerprint = f"{ip}|{ua}" if ip or ua else ""
    return await svc.start_trial(
        user_id=user.id,
        email=email,
        email_verified=verified,
        source_ip=ip,
        claim_fingerprint=fingerprint,
    )


@router.post("/checkout", status_code=status.HTTP_201_CREATED)
async def billing_checkout(
    body: CheckoutRequest,
    user: CurrentUser,
    svc: BillingSvc,
    pay: Pay,
) -> dict[str, Any]:
    from app.application.services.billing_service import live_checkout_open

    if not live_checkout_open(svc.settings):
        # Real-money checkout stays closed for every role until provider approval,
        # business verification, and explicit production acceptance are complete.
        # Owner/admin must not bypass this guard: this endpoint creates LIVE invoices.
        raise HTTPException(
            status_code=503,
            detail={
                "code": "PAYMENTS_NOT_OPEN",
                "message": "Paid plans open soon. You can start the free trial now.",
            },
        )
    if body.method:
        return await plan_payment.open_payment(
            user_id=user.id,
            plan_id=body.plan_id,
            method=body.method,
            providers=pay,
            app_url=(svc.settings.public_app_url or SITE).rstrip("/"),
            api_base=api_base(svc.settings),
        )
    try:
        return await svc.create_checkout(
            user_id=user.id,
            plan_id=body.plan_id,
            pay_currency=body.pay_currency,
            success_url=body.success_url,
            cancel_url=body.cancel_url,
        )
    except (DomainError, HTTPException):
        raise
    except Exception as exc:
        # Never a bare 500 at checkout: log the cause, give the customer a retry.
        step = getattr(exc, "step", "unknown")
        error_type = getattr(exc, "error_type", type(exc).__name__)
        error_text = getattr(exc, "error", str(exc)[:240])
        logger.exception(
            "billing_checkout_unexpected_error",
            user_id=str(user.id),
            plan_id=body.plan_id,
            step=step,
            error_type=error_type,
        )
        privileged = str(getattr(user, "role", "")).lower().endswith(("owner", "admin"))
        message = "Checkout could not be opened. Please try again in a minute."
        if privileged:
            # Owner/admin only: the failing step, so production issues are fixable.
            message = (
                f"{message} [owner diagnostics: step={step}, "
                f"{error_type}: {error_text}]"
            )
        raise ServiceUnavailableError(
            message,
            code="CHECKOUT_TEMPORARILY_UNAVAILABLE",
            details=(
                {"step": step}
                if not privileged
                else {"step": step, "error_type": error_type}
            ),
        ) from exc


@router.post("/cancel")
async def billing_cancel(user: CurrentUser, svc: BillingSvc) -> dict[str, Any]:
    return await svc.cancel_subscription(user_id=user.id)


@router.get("/admin/plans")
async def billing_admin_plans(user: OwnerAdminUser, svc: BillingSvc) -> dict[str, Any]:
    _ = user
    data = await svc.list_plans_with_overrides()
    data["admin"] = True
    return data


@router.patch("/admin/plans/{plan_id}")
async def billing_admin_upsert_plan(
    plan_id: str,
    body: PlanOverrideRequest,
    user: OwnerAdminUser,
    svc: BillingSvc,
) -> dict[str, Any]:
    email = str(getattr(user, "email", "") or "")
    if not is_designated_owner_email(email):
        raise ValidationError(
            "Only the designated owner may edit plans",
            code="OWNER_PLAN_EDIT_FORBIDDEN",
        )
    return await svc.admin_upsert_plan_override(
        plan_id=plan_id,
        actor_user_id=user.id,
        actor_email=email,
        payload=body.model_dump(exclude_unset=True),
    )


@router.post("/admin/assign-plan")
async def billing_admin_assign_plan(
    body: AdminAssignPlanRequest,
    user: OwnerAdminUser,
    svc: BillingSvc,
) -> dict[str, Any]:
    email = str(getattr(user, "email", "") or "")
    if not is_designated_owner_email(email):
        raise ValidationError(
            "Only the designated owner may assign plans",
            code="OWNER_ASSIGN_FORBIDDEN",
        )
    return await svc.admin_assign_plan(
        target_user_id=body.user_id,
        plan_id=body.plan_id,
        days=body.days,
        actor_user_id=user.id,
        actor_email=email,
        reason=body.reason,
    )


@router.get("/admin/orders")
async def billing_admin_orders(
    user: OwnerAdminUser,
    svc: BillingSvc,
    status: str | None = None,
    q: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    """Every order with the customer who placed it."""
    _ = user
    return await svc.admin_list_orders(
        status=status, query=q, limit=limit, offset=offset
    )


class CancelOrderBody(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


@router.post("/admin/orders/{order_id}/cancel")
async def billing_admin_cancel_order(
    order_id: str,
    body: CancelOrderBody,
    user: OwnerAdminUser,
    svc: BillingSvc,
) -> dict[str, Any]:
    """Owner-only cancel (audited). Unpaid invoices are voided; active plans
    end at the paid period end. Payments in progress are refused."""
    email = str(getattr(user, "email", "") or "")
    if not is_designated_owner_email(email):
        raise ValidationError(
            "Only the designated owner may cancel orders",
            code="OWNER_CANCEL_FORBIDDEN",
        )
    return await svc.admin_cancel_order(
        order_id=order_id,
        actor_user_id=user.id,
        actor_email=email,
        reason=body.reason,
    )


@router.get("/admin/revenue")
async def billing_admin_revenue(
    user: OwnerAdminUser, svc: BillingSvc
) -> dict[str, Any]:
    _ = user
    return await svc.admin_revenue_snapshot()


@router.post("/admin/owner-compensation-premium")
async def billing_owner_compensation_premium(
    user: OwnerAdminUser,
    svc: BillingSvc,
) -> dict[str, Any]:
    """Grant Premium to the designated owner only. Target is not request-controlled."""
    email = str(getattr(user, "email", "") or "")
    role = str(getattr(user, "role", "") or "")
    if not is_designated_owner_email(email):
        raise ValidationError(
            "Only the designated owner may execute this grant",
            code="OWNER_GRANT_FORBIDDEN",
        )
    return await svc.grant_owner_compensation_premium(
        actor_user_id=user.id,
        actor_email=email,
        actor_role=role,
    )


@router.post("/internal/reconcile-trials")
async def billing_reconcile_trials(
    svc: BillingSvc,
    settings: Annotated[Settings, Depends(get_settings)],
    x_quantforg_cron_secret: Annotated[
        str | None, Header(alias="x-quantforg-cron-secret")
    ] = None,
) -> dict[str, Any]:
    """Expire due trials. Protected by BILLING_CRON_SECRET."""
    secret = settings.billing_cron_secret
    expected = secret.get_secret_value() if secret else ""
    if not expected:
        raise ValidationError(
            "BILLING_CRON_SECRET is not configured",
            code="CRON_NOT_CONFIGURED",
        )
    import hmac

    if not hmac.compare_digest(
        (x_quantforg_cron_secret or "").encode(), expected.encode()
    ):
        raise ValidationError("Invalid cron secret", code="CRON_FORBIDDEN")
    return await svc.reconcile_expired_trials()


@router.post("/ipn/nowpayments")
async def nowpayments_ipn(
    request: Request,
    svc: BillingSvc,
    x_nowpayments_sig: Annotated[str | None, Header(alias="x-nowpayments-sig")] = None,
) -> dict[str, Any]:
    """Public IPN endpoint — authenticity is the HMAC signature, not auth JWT."""
    try:
        payload = await request.json()
    except Exception as exc:
        raise ValidationError(
            "Invalid IPN JSON body",
            code="IPN_INVALID_JSON",
        ) from exc
    if not isinstance(payload, dict):
        raise ValidationError(
            "IPN body must be a JSON object",
            code="IPN_INVALID_BODY",
        )
    if not x_nowpayments_sig:
        raise ValidationError(
            "Missing x-nowpayments-sig header",
            code="IPN_MISSING_SIGNATURE",
        )
    return await svc.handle_ipn(payload=payload, signature=x_nowpayments_sig)
