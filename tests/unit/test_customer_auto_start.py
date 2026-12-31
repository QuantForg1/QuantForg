"""The robot starts by itself after MT5 verified the customer's account."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import (
    customer_auto_start as cas,
    demo_trial,
    entitlements,
    robot_control_service as rc,
)
from app.application.services.mt5_worker_api import _reported_environment

pytestmark = [pytest.mark.unit]


class Db:
    def __init__(
        self, metadata: Any, control: tuple[str, str] | None = None, choice: str = ""
    ) -> None:
        self.row = {
            "server": "Exness-MT5Trial2",
            "external_account_id": "40000001",
            "metadata": metadata,
            "control_state": control[0] if control else None,
            "control_reason": control[1] if control else None,
            "customer_choice": choice or None,
        }
        self.writes: list[Any] = []

    def fetch(self, _q: str, *_a: Any) -> list[dict[str, Any]]:
        return [self.row]

    def execute_transaction(self, stmts: list[Any]) -> None:
        self.writes.extend(stmts)


def _entitle(monkeypatch: pytest.MonkeyPatch, allowed: bool, source: str = "") -> None:
    monkeypatch.setattr(
        entitlements,
        "check_trading_entitlement",
        lambda **_k: SimpleNamespace(allowed=allowed, source=source, reason=""),
    )


def _run(db: Db, env: str) -> str:
    return cas.auto_start_after_verification(
        broker_account_id=uuid4(), user_id=uuid4(), environment=env, dp=db
    )


def test_demo_starts_without_a_second_press(monkeypatch: pytest.MonkeyPatch) -> None:
    _entitle(monkeypatch, True, "license")
    db = Db({})
    assert _run(db, "demo") == cas.STARTED
    assert len(db.writes) == 2 and "'RUNNING'" in db.writes[0][0]


@pytest.mark.parametrize("answer", ["", "off", "demo"])
def test_live_never_starts_without_the_live_tick(
    monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    _entitle(monkeypatch, True, "license")
    db = Db({"auto_start": answer})
    assert _run(db, "live") == cas.NEEDS_START
    assert db.writes == []


def test_live_starts_when_the_customer_ticked_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _entitle(monkeypatch, True, "license")
    assert _run(Db('{"auto_start": "live"}'), "live") == cas.STARTED


def test_live_still_needs_a_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    _entitle(monkeypatch, False)
    db = Db({"auto_start": "live"})
    assert _run(db, "live") == cas.NEEDS_PLAN
    assert db.writes == []


def test_unknown_account_type_never_starts(monkeypatch: pytest.MonkeyPatch) -> None:
    _entitle(monkeypatch, True, "license")
    assert _run(Db({"auto_start": "live"}), "") == cas.NEEDS_START


def test_existing_choice_is_left_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    _entitle(monkeypatch, True, "license")
    db = Db({}, ("STOPPED", "I want a break"), "STOPPED")
    assert _run(db, "demo") == cas.ALREADY_SET
    assert db.writes == []


def test_trial_account_used_elsewhere_does_not_start(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _entitle(monkeypatch, True, "trial")
    monkeypatch.setattr(demo_trial, "claim_account", lambda *_a: False)
    db = Db({})
    assert _run(db, "demo") == cas.TRIAL_ACCOUNT_USED
    assert db.writes == []


def test_a_database_problem_never_raises() -> None:
    class Broken:
        def fetch(self, *_a: Any) -> Any:
            raise RuntimeError("down")

    assert _run(Broken(), "demo") == cas.UNAVAILABLE  # type: ignore[arg-type]


def test_verified_account_without_a_start_can_be_started() -> None:
    # It used to show RUNNING while no signal was sent, and Start was refused.
    assert rc.default_state({"verification": "connected"}) == rc.STOPPED
    assert rc.default_state({"verification": "verifying"}) == rc.RUNNING
    assert rc.default_state({}) == rc.RUNNING


def test_environment_mt5_reported() -> None:
    assert _reported_environment({"environment": "live"}) == "live"
    assert _reported_environment({"trade_mode": "contest"}) == "demo"
    assert _reported_environment({"environment": "unknown"}) == ""


@pytest.mark.parametrize(
    ("control", "choice", "env", "expected"),
    [
        # Admin Disconnect, then Enable: it was running, so it runs again.
        (("STOPPED", "Admin disable: Disconnected"), "RUNNING", "demo", cas.STARTED),
        (("STOPPED", "Admin disable: Disconnected"), "RUNNING", "live", cas.STARTED),
        # The customer's own Stop or Pause is never undone.
        (("STOPPED", "Admin disable: x"), "STOPPED", "demo", cas.ALREADY_SET),
        (("STOPPED", "Admin disable: x"), "PAUSED", "demo", cas.ALREADY_SET),
        (("PAUSED", "holiday"), "PAUSED", "demo", cas.ALREADY_SET),
        (("EMERGENCY_STOPPED", "Admin x"), "RUNNING", "demo", cas.ALREADY_SET),
        # Never started before: real money still needs the customer's tick.
        (("STOPPED", "Admin disable: x"), "", "live", cas.NEEDS_START),
        (("STOPPED", "Admin disable: x"), "", "demo", cas.STARTED),
    ],
)
def test_robot_continues_after_an_admin_enabled_the_broker(
    monkeypatch: pytest.MonkeyPatch,
    control: tuple[str, str],
    choice: str,
    env: str,
    expected: str,
) -> None:
    _entitle(monkeypatch, True, "license")
    db = Db({}, control, choice)
    assert _run(db, env) == expected
    assert bool(db.writes) is (expected == cas.STARTED)


def test_status_says_why_a_robot_is_not_trading() -> None:
    ready = {"state": rc.ROBOT_READY}
    assert (
        rc.robot_status(
            control_state=rc.STOPPED, connection=ready, entitled=True, chosen=False
        )["label"]
        == "Ready · press Start"
    )
    assert (
        rc.robot_status(
            control_state=rc.STOPPED,
            connection=ready,
            entitled=True,
            account_status="inactive",
        )["label"]
        == "Off · broker disconnected"
    )
