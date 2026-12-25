from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.application.services import fx_rates, news_alerts
from app.domain.interfaces.news import EconomicEvent

NOW = datetime(2026, 12, 4, 13, 0, tzinfo=UTC)


class FakeCal:
    def __init__(self, events: list[EconomicEvent]) -> None:
        self.events = events

    def list_events(self, *, limit: int = 20, as_of: Any = None) -> list[EconomicEvent]:
        return self.events[:limit]


def ev(title: str, country: str, impact: str, minutes: int) -> EconomicEvent:
    return EconomicEvent(
        id=title,
        title=title,
        country=country,
        impact=impact,
        scheduled_at=(NOW + timedelta(minutes=minutes)).isoformat(),
        forecast="200K",
        previous="180K",
    )


@pytest.fixture(autouse=True)
def _reset() -> None:
    news_alerts.reset_for_tests()
    fx_rates.reset_for_tests()


def test_upcoming_events_filters_window_and_impact() -> None:
    cal = FakeCal(
        [
            ev("Non-Farm Payrolls", "USD", "High", 30),
            ev("Retail Sales", "EUR", "Low", 60),
            ev("Old", "USD", "High", -60 * 48),
        ]
    )
    all_ev = news_alerts.upcoming_events(now=NOW, calendar=cal)
    assert [e["title"] for e in all_ev] == ["Non-Farm Payrolls", "Retail Sales"]
    high = news_alerts.upcoming_events(now=NOW, calendar=cal, high_only=True)
    assert [e["title"] for e in high] == ["Non-Farm Payrolls"]
    assert high[0]["high"] is True


def test_prefs_default_off_and_validation() -> None:
    p = news_alerts.get_prefs("u1")
    assert p["enabled"] is False and p["currencies"] == ["USD"]
    with pytest.raises(ValueError):
        news_alerts.set_prefs("u1", enabled=True, minutes_before=7)
    p = news_alerts.set_prefs(
        "u1", enabled=True, minutes_before=30, currencies=["eur", "usd", "xyz"]
    )
    assert p["enabled"] is True and p["minutes_before"] == 30
    assert p["currencies"] == ["USD", "EUR"]


def test_run_once_sends_once_per_user_and_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(
        news_alerts, "_deliver", lambda uid, title, _body: sent.append((uid, title))
    )
    cal = FakeCal(
        [
            ev("Non-Farm Payrolls", "USD", "High", 10),
            ev("ECB Rate", "EUR", "High", 10),
            ev("CPI", "USD", "High", 120),
        ]
    )
    news_alerts.set_prefs("u1", enabled=True, minutes_before=15)
    news_alerts.set_prefs("u2", enabled=False)
    assert news_alerts.run_once(now=NOW, calendar=cal) == 1
    assert sent == [("u1", "USD news in 15 min: Non-Farm Payrolls")]
    # Same minute again: nothing new.
    assert news_alerts.run_once(now=NOW + timedelta(minutes=1), calendar=cal) == 0


def test_no_alert_inside_last_two_minutes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(news_alerts, "_deliver", lambda *_a: None)
    cal = FakeCal([ev("NFP", "USD", "High", 1)])
    news_alerts.set_prefs("u1", enabled=True, minutes_before=5)
    assert news_alerts.run_once(now=NOW, calendar=cal) == 0


class FakeResp:
    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self.payload


class FakeClient:
    def __init__(self, payload: dict[str, Any] | None) -> None:
        self.payload = payload
        self.calls = 0

    def get(self, _url: str) -> FakeResp:
        self.calls += 1
        if self.payload is None:
            raise RuntimeError("down")
        return FakeResp(self.payload)


def test_fx_rates_cache_and_last_good_copy() -> None:
    good = {
        "result": "success",
        "time_last_update_utc": "Fri, 04 Dec 2026 00:00:01 +0000",
        "rates": {"USD": 1, "RWF": 1450.5, "KES": 129.2, "ZZZ": 3},
    }
    c = FakeClient(good)
    r = fx_rates.rates(client=c, now=1000.0)
    assert r["available"] is True and r["rates"]["RWF"] == 1450.5
    assert "ZZZ" not in r["rates"]
    fx_rates.rates(client=c, now=2000.0)
    assert c.calls == 1  # cached
    down = FakeClient(None)
    r2 = fx_rates.rates(client=down, now=1000.0 + fx_rates.TTL_SECONDS + 1)
    assert r2["available"] is True and r2["rates"]["KES"] == 129.2


def test_fx_rates_unavailable_when_never_fetched() -> None:
    r = fx_rates.rates(client=FakeClient(None), now=10.0)
    assert r["available"] is False and r["rates"] == {}
