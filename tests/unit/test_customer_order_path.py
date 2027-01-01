"""One gold signal, all the way to "send this order" on a customer's account.

Every real step runs (slot, login report, queue, claim, sizing, final guard);
only storage and MT5 are left out. No order is sent anywhere.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.application.services import (
    broker_connect_verification as bcv,
    customer_account_assignment as caa,
    entitlements,
)
from app.application.services.customer_signal_fanout import fan_out_signal
from app.application.services.mt5_worker_api import Mt5WorkerApiFacade
from app.application.services.mt5_worker_control_plane import Mt5WorkerControlPlane
from app.application.services.multi_account_dispatch_queue import (
    get_durable_dispatch_queue,
)
from app.application.services.multi_account_oms_execution import (
    authorize_worker_execution,
)
from app.domain.institutional_trading import owner_live_limits as ol

pytestmark = [pytest.mark.unit]

ON = SimpleNamespace(
    multi_account_dispatch_enabled=True,
    multi_account_live_submit_enabled=True,
    multi_account_oms_live_order_send_enabled=True,
)


def _snapshot(
    balance: str, *, positions: int = 0, mode: str = "demo"
) -> dict[str, Any]:
    return {
        "captured_at": datetime.now(UTC).isoformat(),
        "trade_mode": mode,
        "balance": balance,
        "equity": balance,
        "currency": "USD",
        "bid": "3535.00",
        "ask": "3535.25",
        "contract_size": "100.0",
        "tick_value": "1.0",
        "tick_size": "0.01",
        "volume_min": "0.01",
        "volume_step": "0.01",
        "volume_max": "100.0",
        "open_positions": positions,
        "deals_today": [],
    }


@pytest.fixture
def customer(monkeypatch: pytest.MonkeyPatch) -> tuple[Any, UUID, UUID]:
    user, account = uuid4(), uuid4()
    monkeypatch.setattr(caa, "next_unassigned_account", lambda **_k: (user, account))
    monkeypatch.setattr(bcv, "mark", lambda *_a, **_k: True)
    monkeypatch.setattr(
        entitlements,
        "check_trading_entitlement",
        lambda **_k: SimpleNamespace(allowed=True, reason="", source="license"),
    )
    monkeypatch.setattr(ol, "in_owner_session", lambda _now=None: True)
    monkeypatch.setattr(ol, "verified_policy_commission", lambda _s: Decimal("0"))
    api = Mt5WorkerApiFacade(plane=Mt5WorkerControlPlane(service_token="t" * 40))
    wid = api.register(host_code="h", slot_id="demo-a")["worker_id"]
    out = api.report_verification(
        {
            "ok": True,
            "trade_allowed": True,
            "broker_slug": "weltrade",
            "environment": "demo",
            "server": "Weltrade-Demo",
            "login": "43554411",
            "host_code": "h",
            "slot_id": "demo-a",
            "worker_id": wid,
            "balance": 1000.0,
            "equity": 1000.0,
        }
    )
    assert out["worker_ready_applied"] is True
    # What the VPS sends every 30 s must not take the slot out of service.
    api.heartbeat(
        worker_id=UUID(wid), slot_id="demo-a", lifecycle="provisioning", ready=True
    )
    return api.require_worker(UUID(wid)), user, account


def _authorize(customer: Any, snapshot: dict[str, Any]) -> Any:
    worker, user, account = customer
    out = fan_out_signal(
        signal_key=f"M15:{uuid4()}:sell",
        symbol="GOLD",
        side="sell",
        entry=Decimal("3535.00"),
        stop_loss=Decimal("3547.00"),
        take_profit=Decimal("3505.00"),
        timeframe="M15",
        targets=[(user, account)],
        settings=ON,
    )
    assert out["queued"] == 1, out
    queue = get_durable_dispatch_queue()
    job = queue.claim_next(
        worker_id=worker.worker_id, user_id=user, broker_account_id=account
    )
    assert job is not None
    return authorize_worker_execution(
        worker=worker,
        intent_id=job.intent_id,
        job_payload=dict(job.payload or {}),
        job_user_id=job.user_id,
        job_broker_account_id=job.broker_account_id,
        job_idempotency_key=job.idempotency_key,
        account_environment=snapshot["trade_mode"].replace("real", "live"),
        account_snapshot=snapshot,
        settings=ON,
    )


def test_a_connected_demo_customer_gets_the_order(customer: Any) -> None:
    auth = _authorize(customer, _snapshot("1000"))
    assert auth.reasons == ()
    assert auth.order_send_allowed is True
    assert auth.volume == "0.01" and auth.side == "SELL"
    assert auth.stop_loss and auth.take_profit


def test_an_open_position_or_too_small_balance_still_blocks(customer: Any) -> None:
    busy = _authorize(customer, _snapshot("1000", positions=1))
    assert not busy.order_send_allowed
    small = _authorize(customer, _snapshot("20"))
    assert not small.order_send_allowed and small.reasons
