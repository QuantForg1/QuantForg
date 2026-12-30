"""Trend mode must run the owner's auto-resume check itself (30 Dec 2026).

After a deploy Live stayed PAUSED: only the legacy orchestrator triggered the
check, and the one nested in a status page reads a probe without equity.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest

from app.application.services import (
    live_trading_control_service as lts,
    trend_live_executor as tle,
)
from app.domain.institutional_trading.operations.quantforg_position_cap import (
    OWNER_QUANTFORG,
    QUANTFORG_MAGIC,
    classify_position_owner,
)


def test_loop_checks_resume_before_each_cycle(monkeypatch):
    calls: list[str] = []

    def run_once() -> dict[str, Any]:
        calls.append("cycle")
        return {"action": "none"}

    async def stop(_seconds: float) -> None:
        raise asyncio.CancelledError

    executor = SimpleNamespace(run_once=run_once, last_diag={})
    monkeypatch.setattr(tle, "get_trend_executor", lambda *_a: executor)
    monkeypatch.setattr(tle, "resume_live_if_safe", lambda: calls.append("resume"))
    monkeypatch.setattr(tle.asyncio, "sleep", stop)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(tle.trend_live_loop(object()))
    assert calls == ["resume", "cycle"]


def test_failed_check_never_stops_the_robot(monkeypatch):
    def boom() -> None:
        raise RuntimeError("probe")

    monkeypatch.setattr(lts, "resume_live_trading_after_safe_recovery", boom)
    tle.resume_live_if_safe()


def _paused(monkeypatch, *, owner_paused: bool) -> list[str]:
    resumed: list[str] = []

    def resume() -> str:
        resumed.append("ENABLED")
        return "ENABLED"

    ctrl = SimpleNamespace(
        snapshot_state=lambda: "PAUSED",
        owner_paused=owner_paused,
        recovered_from_enabled=True,
        paused_for_safety=False,
        safety_pause_reason=None,
        resume_after_safe_recovery=resume,
    )
    facts = {
        "gateway_online": True,
        "mt5_connected": True,
        "mt5_attached": True,
        "ownership": "OWNED",
        "account_available": True,
        "account_login": 169740464,
        "equity": Decimal("120"),
        "balance": Decimal("120"),
    }
    monkeypatch.delenv("OWNER_APPROVED_MT5_LOGINS", raising=False)
    monkeypatch.setattr(lts, "get_live_trading_controller", lambda: ctrl)
    monkeypatch.setattr(lts, "_auto_resume_allowed", lambda: True)
    monkeypatch.setattr(lts, "_live_probe_facts", lambda **_k: dict(facts))
    monkeypatch.setattr(lts, "autonomous_resume_blockers", lambda _f: [])
    monkeypatch.setattr(lts, "persist_live_trading", lambda _c: True)
    monkeypatch.setattr(lts, "_notify_operator", lambda *_a, **_k: None)
    return resumed


@pytest.mark.parametrize(("owner_paused", "expected"), [(False, 1), (True, 0)])
def test_restart_pause_resumes_but_owner_pause_does_not(
    monkeypatch, owner_paused, expected
):
    resumed = _paused(monkeypatch, owner_paused=owner_paused)
    tle.resume_live_if_safe()
    assert len(resumed) == expected


def test_robot_position_on_a_gold_named_symbol_is_recognised():
    row = {"ticket": 1, "symbol": "GOLD", "magic": QUANTFORG_MAGIC}
    assert classify_position_owner(row) == OWNER_QUANTFORG
