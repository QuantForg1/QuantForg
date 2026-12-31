"""A customer sees their own connected account, not the shared terminal's state."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import pytest

from app.application.services.customer_session_view import session_fields

pytestmark = [pytest.mark.unit]


def _row(state: str, **meta: str) -> dict[str, Any]:
    return {
        "external_account_id": "43554411",
        "server": "Weltrade-Demo",
        "environment": "demo",
        "robot_state": state,
        "metadata": json.dumps(
            {"verification": "connected", "assignment": "connected", **meta}
        ),
    }


def test_connected_account_is_shown_with_its_robot_and_balance() -> None:
    row = _row("RUNNING", balance="1000.5", equity="1000.5", currency="USD")
    out = session_fields(uuid4(), fetch=lambda *_a: [row])
    assert out["broker"] == "Connected" and out["ownership"] == "owned"
    assert out["robot"] == "Running" and out["ux_state"] == "ROBOT_RUNNING"
    assert out["balance"] == "1000.5" and out["server"] == "Weltrade-Demo"
    assert "43554411" not in json.dumps(out)
    layers = out["connection_layers"]
    assert layers["linked"] and layers["authenticated"] and layers["trading_permitted"]
    # Display only: manual orders through the shared terminal stay closed.
    assert "orders_may_submit" not in out and "execution_permitted" not in out


def test_without_a_plan_it_is_connected_but_not_trading() -> None:
    row = _row("RUNNING", assignment="verified_idle")
    out = session_fields(uuid4(), fetch=lambda *_a: [row])
    assert out["broker"] == "Connected" and out["trading"] == "Disabled"
    assert out["connection_layers"]["trading_permitted"] is False


def test_nothing_changes_without_an_account_or_when_storage_fails() -> None:
    assert session_fields(uuid4(), fetch=lambda *_a: []) == {}

    def broken(*_a: Any) -> Any:
        raise RuntimeError("db")

    assert session_fields(uuid4(), fetch=broken) == {}
