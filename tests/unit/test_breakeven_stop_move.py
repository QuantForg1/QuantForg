"""Moving a stop on an open trade must not be sized like a new trade."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest

from app.application.services.equity_peak_store import reset_equity_peak_for_tests
from app.application.services.execution_gateway import ExecutionGateway
from app.application.services.execution_intelligence import ExecutionIntelligenceService
from app.application.services.execution_safety import ExecutionSafetyService
from app.application.services.institutional_execution_engine import (
    InstitutionalExecutionEngine,
)
from app.application.services.institutional_oms_manage_adapter import (
    InstitutionalOmsManageAdapter,
)
from app.application.services.live_account_risk_tracker import (
    LiveAccountRiskTracker,
)
from app.application.services.mt5_order_validation import MT5OrderValidationService
from app.domain.execution_engine.journal import ExecutionJournalStore
from app.domain.interfaces.mt5_client import MT5LoginRequest
from app.infrastructure.brokers.mt5 import MockMT5Client, MT5Adapter


@pytest.fixture(autouse=True)
def _isolated_equity_peak() -> Iterator[None]:
    """The equity peak is process-wide; never leak it into other tests."""
    reset_equity_peak_for_tests()
    yield
    reset_equity_peak_for_tests()


def _port(equity: str) -> tuple[InstitutionalOmsManageAdapter, MT5Adapter]:
    client = MockMT5Client()
    client.known_commission = Decimal("0")
    client.initialize()
    client.login(MT5LoginRequest(login=1, password="p", server="S"))
    adapter = MT5Adapter(client=client, execution_enabled=True)
    real = adapter.account_info

    def small() -> Any:
        return replace(
            real(),
            equity=Decimal(equity),
            balance=Decimal(equity),
            free_margin=Decimal(equity),
        )

    adapter.account_info = small  # type: ignore[method-assign]
    validation = MT5OrderValidationService(adapter=adapter)
    engine = InstitutionalExecutionEngine(
        gateway=ExecutionGateway(adapter=adapter, order_validation=validation),
        safety=ExecutionSafetyService(adapter=adapter, order_validation=validation),
        order_validation=validation,
        intelligence=ExecutionIntelligenceService(),
        journal=ExecutionJournalStore(),
        risk_tracker=LiveAccountRiskTracker(),
    )
    return InstitutionalOmsManageAdapter(engine=engine), adapter


def _book(side: str, current: str) -> tuple[Any, Decimal, Decimal]:
    """Two open 0.01 trades in profit, i.e. the book is at its limit."""
    port, adapter = _port("148")
    tick = adapter.latest_tick("XAUUSD")
    sign = Decimal("1") if side == "buy" else Decimal("-1")
    entry = tick.bid - sign * Decimal("10")
    template = adapter.list_positions()[0]
    trades = [
        replace(
            template,
            ticket=ticket,
            symbol="XAUUSD",
            side=side,
            volume=Decimal("0.01"),
            open_price=entry,
            stop_loss=entry - sign * Decimal(current),
        )
        for ticket in (501, 502)
    ]
    adapter.list_positions = lambda: trades  # type: ignore[method-assign]
    return port, entry, sign


def _move(side: str, *, stop: str, current: str) -> Any:
    port, entry, sign = _book(side, current)
    return port.modify_sltp(
        user_id=uuid4(),
        request_id=f"move-{side}-{stop}",
        symbol="XAUUSD",
        side=side,
        position=501,
        stop_loss=entry + sign * Decimal(stop),
        take_profit=None,
        comment="QF BE",
        connected=True,
        login=1,
    )


def _close(side: str, order_side: str, position: int, volume: str) -> Any:
    port, _, _ = _book(side, "9")
    return port.close_position(
        user_id=uuid4(),
        request_id=f"close-{side}-{order_side}-{position}-{volume}",
        symbol="XAUUSD",
        side=order_side,
        position=position,
        volume=Decimal(volume),
        comment="QF target",
        connected=True,
        login=1,
    )


@pytest.mark.unit
@pytest.mark.trading_core
@pytest.mark.parametrize("side", ["buy", "sell"])
@pytest.mark.parametrize("stop", ["0.5", "-5"])
def test_tighter_stop_is_accepted(side: str, stop: str) -> None:
    result = _move(side, stop=stop, current="9")
    assert result.outcome == "success", result.message


@pytest.mark.unit
@pytest.mark.trading_core
@pytest.mark.parametrize("side", ["buy", "sell"])
def test_wider_stop_over_the_cap_is_still_refused(side: str) -> None:
    result = _move(side, stop="-40", current="9")
    assert result.outcome == "rejected"
    assert "OWNER_SL_RISK" in result.message


@pytest.mark.unit
@pytest.mark.trading_core
@pytest.mark.parametrize("side", ["buy", "sell"])
def test_close_is_accepted_with_a_full_book(side: str) -> None:
    result = _close(side, "sell" if side == "buy" else "buy", 501, "0.01")
    assert result.outcome == "success", result.message


@pytest.mark.unit
@pytest.mark.trading_core
@pytest.mark.parametrize(
    ("order_side", "position", "volume"),
    [("sell", 501, "0.01"), ("buy", 999, "0.01"), ("buy", 501, "0.02")],
)
def test_close_that_could_open_exposure_is_refused(
    order_side: str, position: int, volume: str
) -> None:
    assert _close("sell", order_side, position, volume).outcome != "success"
