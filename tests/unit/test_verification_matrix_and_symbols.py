"""Verification matrix honesty + broker symbol fail-closed rules."""

from __future__ import annotations

from pathlib import Path

from app.domain.broker_connectivity.broker_symbol_validation import (
    validate_broker_symbol,
)
from app.domain.broker_connectivity.broker_verification_evidence import (
    record_verification_success,
)
from app.domain.broker_connectivity.verification_matrix import (
    TARGET_BROKERS,
    build_verification_matrix,
)


def test_matrix_covers_every_other_broker_and_blocks_none(
    monkeypatch, tmp_path: Path
) -> None:
    path = tmp_path / "empty.json"
    monkeypatch.setenv("QF_BROKER_VERIFICATION_EVIDENCE_PATH", str(path))
    rows = {r["broker"]: r for r in build_verification_matrix()["brokers"]}
    assert list(rows) == list(TARGET_BROKERS)
    assert "weltrade" not in rows
    assert all(r["connectable"] for r in rows.values())
    # Recorded Windows logins survive a deploy; an owner approval is not a login.
    assert rows["xm"]["live"]["status"] == "PASS"
    assert rows["xm"]["live"]["server"] == "XMGlobal-MT5 20"
    assert rows["exness"]["live"]["status"] == "WAITING"
    for slug in ("deriv", "tickmill", "vantage", "roboforex"):
        assert rows[slug]["display_label"] == "Open"
        assert rows[slug]["trade_allowed"] is True
        assert rows[slug]["demo"]["status"] == "WAITING"
        assert rows[slug]["live"]["status"] == "WAITING"


def test_customer_login_proves_the_opened_broker(monkeypatch, tmp_path: Path) -> None:
    from app.application.services import verified_broker_servers as vbs

    monkeypatch.setenv("QF_BROKER_VERIFICATION_EVIDENCE_PATH", str(tmp_path / "e.json"))
    row = {
        "name": "Deriv-Demo",
        "environment": "demo",
        "logins": 1,
        "verified_at": "2026-12-31T08:00:00+00:00",
    }
    monkeypatch.setattr(vbs, "_all", lambda: {"deriv": [row]})
    deriv = next(
        r for r in build_verification_matrix()["brokers"] if r["broker"] == "deriv"
    )
    assert deriv["display_label"] == "Verified"
    assert deriv["demo"]["status"] == "PASS"
    assert deriv["live"]["status"] == "WAITING"


def test_matrix_pass_after_evidence(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / "ev.json"
    monkeypatch.setenv("QF_BROKER_VERIFICATION_EVIDENCE_PATH", str(path))
    record_verification_success(
        broker_slug="xm",
        server="XMGlobal-MT5",
        environment="demo",
        login=55,
        trade_allowed=True,
        market_data_ok=True,
        balance=100.0,
        path=path,
    )
    matrix = build_verification_matrix()
    xm = next(r for r in matrix["brokers"] if r["broker"] == "xm")
    assert xm["connectable"] is True
    assert xm["demo"]["status"] == "PASS"
    assert xm["demo"]["server"] == "XMGlobal-MT5"


def test_symbol_validation_fail_closed_without_session() -> None:
    result = validate_broker_symbol(
        broker_slug="exness", symbol="XAUUSD", session_symbols=None
    )
    assert result.ok is False
    assert result.reason == "broker_session_symbols_unavailable"


def test_symbol_validation_weltrade_delegated() -> None:
    result = validate_broker_symbol(broker_slug="weltrade", symbol="XAUUSD")
    assert result.ok is True


def test_symbol_validation_volume_step() -> None:
    result = validate_broker_symbol(
        broker_slug="ic-markets",
        symbol="EURUSD",
        volume=0.03,
        session_symbols=[
            {"name": "EURUSD", "volume_min": 0.01, "volume_step": 0.01, "digits": 5}
        ],
    )
    assert result.ok is True
    bad = validate_broker_symbol(
        broker_slug="ic-markets",
        symbol="EURUSD",
        volume=0.015,
        session_symbols=[
            {"name": "EURUSD", "volume_min": 0.01, "volume_step": 0.01, "digits": 5}
        ],
    )
    assert bad.ok is False
