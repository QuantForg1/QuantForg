from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.application.services import customer_signal_fanout as fo
from app.application.services.multi_account_dispatch_queue import (
    get_durable_dispatch_queue,
)
from app.application.services.multi_account_oms_execution import _signal_age_reason

pytestmark = [pytest.mark.unit]

ON = SimpleNamespace(
    multi_account_dispatch_enabled=True, multi_account_live_submit_enabled=False
)
OFF = SimpleNamespace(
    multi_account_dispatch_enabled=False, multi_account_live_submit_enabled=False
)


def _fan(targets, settings=ON, key=None):
    return fo.fan_out_signal(
        signal_key=key or f"M15|{uuid4()}|buy",
        symbol="XAUUSD",
        side="buy",
        entry=D("2000.30"),
        stop_loss=D("1990.30"),
        take_profit=D("2020.30"),
        timeframe="M15",
        targets=targets,
        settings=settings,
    )


def test_owner_switch_off_queues_nothing() -> None:
    assert _fan([(uuid4(), uuid4())], settings=OFF)["skipped"] == "dispatch_disabled"


def test_no_ready_accounts() -> None:
    assert _fan([])["skipped"] == "no_ready_accounts"


def test_one_job_per_ready_account_and_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = {
        "source": "user",
        "planned_risk_pct": "1",
        "aggregate_open_risk_pct": "2",
        "max_lot": "0.10",
        "daily_loss_pct": "3",
        "max_concurrent_positions": 2,
    }
    monkeypatch.setattr(
        "app.application.services.user_risk_preferences_service.get_user_risk_preferences",
        lambda _uid: payload,
    )
    a, b = (uuid4(), uuid4()), (uuid4(), uuid4())
    key = f"M15|{uuid4()}|buy"
    first = _fan([a, b], key=key)
    assert first["targets"] == 2 and first["jobs"] == 2
    again = _fan([a, b], key=key)
    assert again["jobs"] == 2  # same jobs returned, not duplicated
    q = get_durable_dispatch_queue()
    jobs = [
        j
        for j in q._jobs.values()
        if j.payload.get("signal_at") and str(j.user_id) in {str(a[0]), str(b[0])}
    ]
    assert len(jobs) == 2
    assert first["queued"] == 2, [(j.state, j.block_reason) for j in jobs]


def test_signal_age_check() -> None:
    now = datetime.now(UTC)
    assert _signal_age_reason({}, now) == ""
    assert (
        _signal_age_reason({"signal_at": (now - timedelta(minutes=2)).isoformat()}, now)
        == ""
    )
    assert (
        _signal_age_reason(
            {"signal_at": (now - timedelta(minutes=11)).isoformat()}, now
        )
        == "signal_expired"
    )
