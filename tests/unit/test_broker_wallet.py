"""Wallet rules in front of the database: amounts, messages, admin only."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import broker_wallet as bw
from app.presentation.routers import broker_wallet as router

pytestmark = [pytest.mark.unit]


def _row(**over: Any) -> dict[str, Any]:
    return {
        "id": uuid4(),
        "reference": "D-1",
        "kind": "deposit",
        "method": "bank",
        "amount": Decimal("50"),
        "status": "completed",
        "created_at": datetime.now(UTC),
        **over,
    }


@pytest.mark.parametrize("bad", ["", "abc", "9.99", "10000.01", "-50", "NaN", "10.005"])
def test_bad_amounts_never_reach_the_database(bad: str) -> None:
    with pytest.raises(bw.WalletError) as err:
        bw.parse_amount(bad)
    assert err.value.code == "AMOUNT" and err.value.status == 422


def test_request_is_sent_with_its_key_and_shown_in_plain_words() -> None:
    calls: list[tuple[Any, ...]] = []

    def fetch(*a: Any) -> list[dict[str, Any]]:
        calls.append(a)
        return [_row()]

    out = bw.create_request(
        uuid4(),
        kind="deposit",
        method="bank",
        amount="50",
        idempotency_key="k" * 10,
        fetch=fetch,
    )
    assert out["amount"] == "50.00" and out["method_label"] == "Bank transfer"
    assert "k" * 10 in calls[0]
    with pytest.raises(bw.WalletError):
        bw.create_request(
            uuid4(),
            kind="deposit",
            method="cash",
            amount="50",
            idempotency_key="k" * 10,
            fetch=fetch,
        )
    assert len(calls) == 1


def test_database_refusals_become_clear_messages() -> None:
    def refuse(*_a: Any) -> Any:
        raise RuntimeError("WALLET:NOT_ENOUGH_BALANCE")

    def broken(*_a: Any) -> Any:
        raise RuntimeError("connection lost host=secret")

    with pytest.raises(bw.WalletError) as err:
        bw.decide(uuid4(), status="completed", actor_id=uuid4(), fetch=refuse)
    assert err.value.status == 409 and "balance" in err.value.message
    with pytest.raises(bw.WalletError) as err:
        bw.overview(uuid4(), fetch=broken)
    assert err.value.status == 503 and "secret" not in err.value.message


def test_empty_wallet_is_zero_practice_money() -> None:
    out = bw.overview(uuid4(), fetch=lambda *_a: [])
    assert out["balance"] == "0.00" and out["real_money"] is False
    assert not any(m["can_withdraw"] for m in out["methods"])


def test_every_route_is_admin_only_and_real_money_is_refused_in_sql() -> None:
    for route in router.router.routes:
        names = {d.call.__qualname__ for d in route.dependant.dependencies}  # type: ignore[attr-defined]
        assert any(n.startswith("require_roles") for n in names), route
    sql = next(Path("supabase/migrations").glob("*_broker_wallet_practice.sql"))
    assert sql.read_text().count("CHECK (mode = 'practice')") == 2
