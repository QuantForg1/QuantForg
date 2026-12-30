"""Status, market-data fallback and pool budget seen wrong in Production, 30 Dec."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest

from app.application.services import (
    live_trading_control_service as lts,
    trend_live_executor as tle,
    trend_signal_feed as tsf,
)
from app.domain.institutional_trading import broker_clock
from core.database.session import engine_max_overflow

NOW = datetime(2026, 12, 30, 15, 30, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _clock():
    broker_clock.reset_for_tests()
    yield
    broker_clock.reset_for_tests()


def _executor(monkeypatch, *, age_seconds: float | None, reason: str = "NO_SIGNAL"):
    monkeypatch.setenv("QF_LIVE_STRATEGY", "trend")
    monkeypatch.delenv("QF_TREND_INTERVAL_SECONDS", raising=False)
    diag: dict[str, Any] = {}
    if age_seconds is not None:
        at = NOW - timedelta(seconds=age_seconds)
        diag = {"at": at.isoformat(), "reason": reason}
    monkeypatch.setattr(
        tle, "get_trend_executor", lambda *_a: SimpleNamespace(last_diag=diag)
    )


@pytest.mark.parametrize(
    ("age", "reason", "worker", "scheduler"),
    [
        (None, "", "STARTING", "STARTING"),
        (20, "NO_SIGNAL", "RUNNING", "RUNNING"),
        (20, "GATEWAY_UNREACHABLE", "DEGRADED", "RUNNING"),
        (900, "NO_SIGNAL", "ERROR", "SCHEDULER_STALLED"),
    ],
)
def test_trend_loop_status(monkeypatch, age, reason, worker, scheduler):
    _executor(monkeypatch, age_seconds=age, reason=reason)
    status = tle.trend_loop_status(NOW)
    assert status is not None
    assert (status["worker_state"], status["scheduler_state"]) == (worker, scheduler)


def test_legacy_status_is_kept_when_trend_is_not_the_live_strategy(monkeypatch):
    monkeypatch.delenv("QF_LIVE_STRATEGY", raising=False)
    out = {"worker_state": "ERROR", "scheduler_state": "SCHEDULER_STALLED"}
    lts._overlay_trend_loop_status(out)
    assert out["worker_state"] == "ERROR"


def _rates(monkeypatch, times: list[datetime]) -> None:
    rates = [
        SimpleNamespace(open_time=t, open=1, high=2, low=0.5, close=1.5) for t in times
    ]
    adapter = SimpleNamespace(copy_rates_from_pos=lambda *_a: rates)
    monkeypatch.setattr(
        tle,
        "get_trend_executor",
        lambda *_a: SimpleNamespace(adapter=adapter, gold_symbol=lambda: "GOLD"),
    )


def _twelve_down(monkeypatch) -> None:
    def fail(_tf: str, _count: int) -> list[Any]:
        raise RuntimeError("twelvedata_error")

    monkeypatch.setattr(tsf, "_twelve_fetch", fail)


def test_mt5_bars_replace_a_failed_provider_in_utc(monkeypatch):
    _twelve_down(monkeypatch)
    _rates(monkeypatch, [NOW + timedelta(hours=2), NOW + timedelta(hours=1)])
    broker_clock.set_for_tests(timedelta(hours=2))
    bars = tsf.fetch_bars("H1", 2)
    assert [b.open_time for b in bars] == [NOW - timedelta(hours=1), NOW]


def test_mt5_bars_are_refused_without_a_known_server_clock(monkeypatch):
    _twelve_down(monkeypatch)
    _rates(monkeypatch, [NOW])
    with pytest.raises(RuntimeError, match="mt5_server_clock_unknown"):
        tsf.fetch_bars("H1", 1)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("postgresql+asyncpg://u:p@aws-1.pooler.supabase.com:5432/db", 5),
        ("postgresql+asyncpg://u:p@aws-1.pooler.supabase.com:6543/db", 10),
        ("postgresql+asyncpg://u:p@db.internal:5432/db", 10),
    ],
)
def test_engine_overflow_fits_the_session_pooler(url, expected):
    settings: Any = SimpleNamespace(
        database_url=url, postgres_pool_size=5, postgres_max_overflow=10
    )
    assert engine_max_overflow(settings) == expected


def test_status_reads_balance_from_the_connected_account(monkeypatch):
    calls: list[int] = []

    def fill(out: dict[str, Any]) -> None:
        calls.append(1)
        out["equity"] = out["balance"] = Decimal("120")

    facts = lts._empty_probe_facts() | {"gateway_online": True}
    monkeypatch.setattr(lts, "_live_probe_facts", lambda **_k: facts)
    monkeypatch.setattr(lts, "_fill_from_adapter_account", fill)
    payload = lts.build_live_trading_status()
    assert calls == [1]
    assert "120" in str(payload)
