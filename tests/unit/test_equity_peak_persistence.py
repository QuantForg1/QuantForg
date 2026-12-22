from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.application.services import equity_peak_store as eps


@pytest.fixture(autouse=True)
def _reset():
    eps.reset_equity_peak_for_tests()
    yield
    eps.reset_equity_peak_for_tests()


def test_sql_is_atomic_and_never_lowers():
    sql = eps._UPSERT_PEAK
    assert "ON CONFLICT (id) DO UPDATE" in sql
    assert "GREATEST(" in sql
    assert "peak_at" in sql and "RETURNING peak_equity, peak_at" in sql
    assert "ADD COLUMN IF NOT EXISTS peak_at" in eps._PEAK_MIGRATE


class _FakeDB:
    """Emulates the single-row upsert with GREATEST semantics."""

    def __init__(self):
        self.peak = None
        self.fail = False

    def fetch(self, _sql, value):
        if self.fail:
            raise OSError("db down")
        v = Decimal(str(value))
        self.peak = v if self.peak is None else max(self.peak, v)
        return [{"peak_equity": self.peak, "peak_at": datetime.now(UTC)}]


@pytest.fixture
def db(monkeypatch):
    fake = _FakeDB()
    monkeypatch.setattr(eps, "_testing", lambda: False)
    monkeypatch.setattr(eps, "ensure_equity_peak_schema", lambda: None)
    import app.infrastructure.persistence.direct_postgres as dp

    monkeypatch.setattr(dp, "direct_postgres_available", lambda: True)
    monkeypatch.setattr(dp, "fetch", fake.fetch)
    return fake


def test_restart_keeps_peak(db):
    assert eps.observe_equity_peak(Decimal("1200")) == (Decimal("1200"), True)
    eps.reset_equity_peak_for_tests()  # simulated process restart / redeploy
    peak, ok = eps.observe_equity_peak(Decimal("1000"))
    assert ok and peak == Decimal("1200")


def test_short_outage_uses_cache_then_fails_closed(db, monkeypatch):
    eps.observe_equity_peak(Decimal("1500"))
    db.fail = True
    peak, ok = eps.observe_equity_peak(Decimal("1400"))
    assert ok and peak == Decimal("1500")
    eps.reset_equity_peak_for_tests()  # restart during the outage: no cache
    assert eps.observe_equity_peak(Decimal("1400")) == (None, False)
