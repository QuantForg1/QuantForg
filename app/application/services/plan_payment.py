"""Paying for a plan on our own page: a coin address, or a Binance Pay order.

Crypto payments are confirmed by the signed notification billing already
handles. A Binance Pay order has no signed notification we rely on, so it is
looked up at Binance while the customer waits and when Binance calls us.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import secrets
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.application.services import billing_service as bs, broker_wallet as bw
from app.domain.billing.binance_pay import trade_no
from app.domain.billing.plans import get_plan
from app.domain.exceptions.base import (
    NotFoundError,
    ServiceUnavailableError,
    ValidationError,
)
from core.logging import get_logger

logger = get_logger(__name__)

OPEN = ("pending_payment", "confirming", "partially_paid")
_COLUMNS = (
    "id, order_code, user_id, plan_id, license_tier, amount_usd, currency, status, "
    "provider, provider_status, invoice_url, metadata, created_at"
)


def coins() -> list[dict[str, str]]:
    return [
        {"id": key, "label": c.label, "symbol": c.symbol, "network": c.network_name}
        for key, c in bw.COINS.items()
    ]


def _view(row: Any) -> dict[str, Any]:
    raw = row["metadata"]
    meta = json.loads(raw) if isinstance(raw, str) else (raw or {})
    pay = meta.get("pay") or {}
    coin = bw.COINS.get(str(pay.get("method")))
    return {
        "order_code": row["order_code"],
        "plan_id": row["plan_id"],
        "amount": f"{Decimal(str(row['amount_usd'])):.2f}",
        "status": row["status"],
        "provider_status": row["provider_status"] or "",
        "method": pay.get("method") or "",
        "symbol": coin.symbol if coin else "USDT",
        "network": coin.network_name if coin else "Binance Pay",
        "address": pay.get("address") or "",
        "extra_id": pay.get("extra_id") or "",
        "pay_amount": pay.get("pay_amount") or "",
        "checkout_url": pay.get("checkout_url") or "",
        "expires_at": pay.get("expires_at"),
        "reference": row["order_code"],
    }


async def _one(session: Any, sql: str, params: dict[str, Any]) -> Any:
    return (await session.execute(text(sql), params)).mappings().first()


def _open_at_provider(
    providers: bw.Providers,
    *,
    method: str,
    amount: Decimal,
    code: str,
    title: str,
    page_url: str,
    api_base: str,
) -> tuple[dict[str, Any], str]:
    """What the customer needs to pay, and the provider's id. Blocking."""
    if method == bw.BINANCE:
        assert providers.binance is not None
        link = providers.binance.open_order(
            reference=code,
            usdt=amount,
            return_url=page_url,
            webhook_url=f"{api_base}/billing/binance",
        )
        return (
            {
                "method": method,
                "checkout_url": link,
                "pay_amount": bw.plain_amount(amount),
            },
            f"bpay:{trade_no(code)}",
        )
    assert providers.crypto is not None
    paid = bw.open_coin_payment(
        providers.crypto,
        coin=method,
        usd=amount,
        reference=code,
        description=title,
        callback_url=f"{api_base}/billing/ipn/nowpayments",
    )
    expires = paid.expires.isoformat() if paid.expires else None
    return (
        {
            "method": method,
            "address": paid.address,
            "extra_id": paid.extra_id,
            "pay_amount": paid.pay_amount,
            "expires_at": expires,
        },
        paid.payment_id,
    )


async def open_payment(
    *,
    user_id: UUID,
    plan_id: str,
    method: str,
    providers: bw.Providers,
    app_url: str,
    api_base: str,
) -> dict[str, Any]:
    from app.domain.billing.plan_overrides import fetch_overrides, resolve_plan_amount

    plan = get_plan(plan_id)
    if plan is None:
        raise ValidationError("Unknown plan", code="UNKNOWN_PLAN")
    if method != bw.BINANCE and method not in bw.COINS:
        raise ValidationError("Choose a payment method", code="UNKNOWN_METHOD")
    if not providers.ready(method):
        raise ServiceUnavailableError(
            "This payment method is not available right now",
            code="PAYMENT_METHOD_UNAVAILABLE",
        )
    uow = await bs._uow()
    try:
        session = uow._require_session()
        override = (await fetch_overrides(session)).get(plan.plan_id)
        if override and override.get("active") is False:
            raise ValidationError("That plan is not available", code="UNKNOWN_PLAN")
        amount = resolve_plan_amount(plan, override)
        # Going back and forth shows the same address, not a new order each time.
        same = await _one(
            session,
            f"SELECT {_COLUMNS} FROM billing_orders WHERE user_id = :user "  # noqa: S608
            "AND plan_id = :plan AND amount_usd = :amount "
            "AND status = 'pending_payment' AND metadata->'pay'->>'method' = :method "
            "AND created_at > timezone('utc', now()) - interval '10 minutes' "
            "ORDER BY created_at DESC LIMIT 1",
            {
                "user": str(user_id),
                "plan": plan.plan_id,
                "amount": amount,
                "method": method,
            },
        )
        if same is not None:
            return _view(same)
        code = bs._order_code()
        page = f"{app_url}/billing/checkout?order={code}"
        await session.execute(
            text(
                "INSERT INTO billing_orders (order_code, user_id, plan_id, "
                "license_tier, amount_usd, currency, provider, status) VALUES "
                "(:code, :user, :plan, :tier, :amount, 'usd', :provider, "
                "'pending_payment')"
            ),
            {
                "code": code,
                "user": str(user_id),
                "plan": plan.plan_id,
                "tier": plan.license_tier,
                "amount": str(amount),
                "provider": "binance_pay" if method == bw.BINANCE else "nowpayments",
            },
        )
        await session.commit()
        try:
            pay, payment_id = await asyncio.to_thread(
                _open_at_provider,
                providers,
                method=method,
                amount=amount,
                code=code,
                title=f"QuantForg {plan.name} monthly subscription",
                page_url=page,
                api_base=api_base,
            )
        except (RuntimeError, ValueError) as exc:
            logger.warning(
                "plan_payment_open_failed", method=method, error=str(exc)[:200]
            )
            await session.execute(
                text(
                    "UPDATE billing_orders SET status = 'payment_failed', "
                    "provider_status = 'not_created', "
                    "updated_at = timezone('utc', now()) WHERE order_code = :code"
                ),
                {"code": code},
            )
            await session.commit()
            raise ServiceUnavailableError(
                "We could not open this payment. Try another method.",
                code="PAYMENT_NOT_OPENED",
            ) from exc
        invoice = f"INV-{datetime.now(UTC):%Y%m%d}-{secrets.token_hex(4).upper()}"
        row = await _one(
            session,
            "UPDATE billing_orders SET invoice_url = :page, "  # noqa: S608
            "invoice_number = :invoice, provider_payment_id = :payment_id, "
            "pay_currency = :currency, "
            "metadata = metadata || CAST(:meta AS jsonb), "
            "updated_at = timezone('utc', now()) "
            f"WHERE order_code = :code RETURNING {_COLUMNS}",
            {
                "page": page,
                "invoice": invoice,
                "payment_id": payment_id,
                "currency": "usdt" if method == bw.BINANCE else method,
                "meta": json.dumps({"pay": pay}),
                "code": code,
            },
        )
        await session.commit()
        logger.info("plan_payment_opened", order_code=code, method=method)
        return _view(row)
    finally:
        with contextlib.suppress(Exception):
            await uow.__aexit__(None, None, None)


async def payment_status(
    svc: bs.BillingService,
    *,
    order_code: str,
    user_id: UUID | None,
    providers: bw.Providers,
) -> dict[str, Any]:
    """One order. ``user_id`` is None only for Binance's own call."""
    uow = await bs._uow()
    try:
        session = uow._require_session()
        find = (
            f"SELECT {_COLUMNS} FROM billing_orders "  # noqa: S608
            "WHERE order_code = :code "
            "AND (CAST(:user AS uuid) IS NULL OR user_id = CAST(:user AS uuid))"
        )
        params = {"code": order_code, "user": str(user_id) if user_id else None}
        row = await _one(session, find, params)
        if row is None:
            raise NotFoundError("Order not found", code="INVOICE_NOT_FOUND")
        binance = providers.binance
        if row["provider"] != "binance_pay" or row["status"] not in OPEN or not binance:
            return _view(row)
        await session.rollback()  # no transaction stays open while Binance answers
        try:
            order = await asyncio.to_thread(binance.find_order, order_code)
        except RuntimeError:
            return _view(row)
        state = str(order.get("status") or "").upper()
        if str(order.get("merchantTradeNo") or "") != trade_no(order_code):
            logger.error("plan_payment_mismatch", order_code=order_code)
            return _view(row)
        # Locked: two answers at once must not add the paid time twice.
        row = await _one(session, f"{find} FOR UPDATE", params)
        if row is None or row["status"] not in OPEN:
            await session.rollback()
            return await _reread(session, find, params)
        exact = order.get("currency") == "USDT" and Decimal(
            str(order.get("orderAmount") or 0)
        ) == Decimal(str(row["amount_usd"]))
        result = ""
        if state == "PAID" and exact:
            result = await svc._fulfill_finished(
                session,
                order=row,
                payment_id=f"bpay:{trade_no(order_code)}",
                pay_currency="usdt",
                provider="binance_pay",
            )
        elif state == "PAID":
            logger.error("plan_payment_amount_mismatch", order_code=order_code)
        elif state in ("EXPIRED", "CANCELED", "ERROR"):
            await session.execute(
                text(
                    "UPDATE billing_orders SET status = :status, "
                    "provider_status = :state, "
                    "updated_at = timezone('utc', now()) WHERE id = :id"
                ),
                {
                    "status": "expired" if state == "EXPIRED" else "payment_failed",
                    "state": state.lower(),
                    "id": str(row["id"]),
                },
            )
        await session.commit()
        if result:
            with contextlib.suppress(Exception):
                await svc._queue_ipn_emails(
                    order=row, payment_status="finished", result=result
                )
        return await _reread(session, find, params)
    finally:
        with contextlib.suppress(Exception):
            await uow.__aexit__(None, None, None)


async def _reread(session: Any, find: str, params: dict[str, Any]) -> dict[str, Any]:
    return _view(await _one(session, find, params))


async def handle_binance_call(
    svc: bs.BillingService, payload: dict[str, Any], *, providers: bw.Providers
) -> None:
    """Binance says something happened; the order itself is asked for again."""
    number = bw.trade_number(payload)
    if not number.startswith("qf") or len(number) != 26:
        return
    code = f"qf_{number[2:10]}_{number[10:]}"
    with contextlib.suppress(NotFoundError):
        await payment_status(svc, order_code=code, user_id=None, providers=providers)
