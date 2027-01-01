"""Plan payments on our own page, against a real PostgreSQL (RUN_INTEGRATION=1)."""

from __future__ import annotations

import asyncio
import os
import uuid
from types import SimpleNamespace
from typing import Any

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION") != "1",
        reason="Set RUN_INTEGRATION=1 to run integration tests",
    ),
]

TABLES = (
    "CREATE TABLE users (id uuid PRIMARY KEY, email text, "
    "subscription_plan_id text, subscription_status text, "
    "subscription_expires_at timestamptz, subscription_provider text, "
    "updated_at timestamptz)",
    "CREATE TABLE licenses (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), "
    "user_id uuid, tier text, status text, seats int, issued_at timestamptz, "
    "expires_at timestamptz, revoked_at timestamptz, notes text, "
    "created_at timestamptz DEFAULT now(), updated_at timestamptz)",
    "CREATE TABLE billing_orders (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), "
    "order_code text UNIQUE, user_id uuid, plan_id text, license_tier text, "
    "amount_usd numeric(12,2), currency text, provider text, "
    "provider_invoice_id text, provider_payment_id text, pay_currency text, "
    "invoice_url text, invoice_number text, status text, "
    "provider_status text NOT NULL DEFAULT '', period_start timestamptz, "
    "period_end timestamptz, paid_at timestamptz, expires_at timestamptz, "
    "metadata jsonb NOT NULL DEFAULT '{}', "
    "created_at timestamptz NOT NULL DEFAULT timezone('utc', now()), "
    "updated_at timestamptz)",
    "CREATE TABLE billing_trials (user_id uuid, status text, "
    "converted_at timestamptz, updated_at timestamptz)",
)


class Binance:
    def __init__(self) -> None:
        self.opened: list[dict[str, Any]] = []
        self.answer: dict[str, Any] = {"status": "INITIAL"}

    def open_order(self, **kwargs: Any) -> str:
        self.opened.append(kwargs)
        return "https://pay.binance.com/checkout/x"

    def find_order(self, reference: str) -> dict[str, Any]:
        return {
            "merchantTradeNo": reference.replace("_", ""),
            "currency": "USDT",
            "orderAmount": str(self.opened[-1]["usdt"]),
            **self.answer,
        }


class Crypto:
    def create_payment(self, body: dict[str, Any]) -> dict[str, Any]:
        self.body = body
        return {
            "payment_id": 9,
            "pay_address": "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t",
            "pay_amount": 49.5,
            "pay_currency": body["pay_currency"],
        }

    def get_payment(self, payment_id: str) -> dict[str, Any]:
        return {}


async def test_one_payment_adds_the_paid_time_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

    from app.application.services import (
        affiliates,
        billing_service as bs,
        plan_payment,
        referral_rewards,
    )
    from app.application.services.broker_wallet import Providers
    from app.domain.billing import plan_overrides
    from app.domain.exceptions.base import NotFoundError, ServiceUnavailableError

    schema = f"qf_plan_{uuid.uuid4().hex[:8]}"
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    user, db = os.environ["POSTGRES_USER"], os.environ["POSTGRES_DB"]
    password = os.environ.get("POSTGRES_PASSWORD", "")
    engine = create_async_engine(
        f"postgresql+asyncpg://{user}:{password}@/{db}?host={host}&port={port}",
        connect_args={"server_settings": {"search_path": f"{schema},public"}},
    )

    class Uow:
        async def open(self) -> Uow:
            self.session = AsyncSession(engine, expire_on_commit=False)
            return self

        def _require_session(self) -> AsyncSession:
            return self.session

        async def __aexit__(self, *_a: object) -> None:
            await self.session.close()

    rewards: list[str] = []

    async def none(*_a: Any, **_k: Any) -> dict[str, Any]:
        return {}

    async def reward(*_a: Any, **kwargs: Any) -> None:
        rewards.append(str(kwargs["order_id"]))

    monkeypatch.setattr(bs, "_uow", lambda: Uow().open())
    monkeypatch.setattr(plan_overrides, "fetch_overrides", none)
    monkeypatch.setattr(referral_rewards, "apply_referral_rewards", reward)
    monkeypatch.setattr(affiliates, "record_affiliate_commission", reward)
    svc = bs.BillingService(
        SimpleNamespace(billing_grace_days=3, billing_period_days=30)  # type: ignore[arg-type]
    )
    monkeypatch.setattr(svc, "_queue_ipn_emails", none)
    buyer = uuid.uuid4()
    binance, crypto = Binance(), Crypto()
    providers = Providers(crypto=crypto, binance=binance)

    async def scalar(sql: str) -> Any:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()

    async def buy(method: str, using: Providers = providers) -> dict[str, Any]:
        return await plan_payment.open_payment(
            user_id=buyer,
            plan_id="starter",
            method=method,
            providers=using,
            app_url="https://site.test",
            api_base="https://api.test",
        )

    async def status(code: str, who: uuid.UUID = buyer) -> dict[str, Any]:
        return await plan_payment.payment_status(
            svc, order_code=code, user_id=who, providers=providers
        )

    try:
        async with engine.begin() as conn:
            await conn.execute(text(f"CREATE SCHEMA {schema}"))
            for table in TABLES:
                await conn.execute(text(table))
            await conn.execute(text("INSERT INTO users (id) VALUES (:u)"), {"u": buyer})

        # Crypto: our page shows the address, and the existing signed
        # notification finds the order by this reference.
        coin = await buy("usdttrc20")
        assert coin["address"].startswith("TR7") and coin["pay_amount"] == "49.5"
        assert crypto.body["order_id"] == coin["order_code"]
        assert crypto.body["ipn_callback_url"].endswith("/billing/ipn/nowpayments")
        assert (await buy("usdttrc20"))["order_code"] == coin["order_code"]

        first = await buy("binance_pay")
        code = first["order_code"]
        assert first["checkout_url"] and code != coin["order_code"]
        assert (await status(code))["status"] == "pending_payment"
        with pytest.raises(NotFoundError):
            await status(code, uuid.uuid4())

        # Paid with another amount: nothing opens by itself.
        binance.answer = {"status": "PAID", "orderAmount": "1"}
        assert (await status(code))["status"] == "pending_payment"
        assert await scalar("SELECT count(*) FROM licenses") == 0

        binance.answer = {"status": "PAID"}
        number = code.replace("_", "")
        call = {"data": f'{{"merchantTradeNo":"{number}"}}'}
        await asyncio.gather(
            *[status(code) for _ in range(6)],
            plan_payment.handle_binance_call(svc, call, providers=providers),
        )
        assert (await status(code))["status"] == "active"
        assert await scalar("SELECT count(*) FROM licenses") == 1
        days = await scalar(
            "SELECT extract(epoch FROM expires_at - now()) / 86400 FROM licenses"
        )
        assert 32.9 < float(days) <= 33
        assert len(rewards) == 2  # one referral check, one affiliate check

        with pytest.raises(ServiceUnavailableError):
            await buy("binance_pay", Providers(crypto=crypto))
    finally:
        async with engine.begin() as conn:
            await conn.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        await engine.dispose()
