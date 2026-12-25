from datetime import UTC, datetime

import pytest

from app.application.services import session_alerts as sa


@pytest.fixture(autouse=True)
def _reset():
    sa.reset_for_tests()
    yield
    sa.reset_for_tests()


def test_open_times_follow_daylight_saving():
    winter = datetime(2026, 1, 14, 6, tzinfo=UTC)
    summer = datetime(2026, 7, 15, 6, tzinfo=UTC)
    assert sa.open_at("london", winter).hour == 8
    assert sa.open_at("london", summer).hour == 7
    assert sa.open_at("newyork", winter).hour == 13
    assert sa.open_at("newyork", summer).hour == 12


def test_prefs_validate_and_default_off():
    assert sa.get_prefs("u1")["enabled"] is False
    with pytest.raises(ValueError):
        sa.set_prefs("u1", enabled=True, sessions=[], minutes_before=15)
    with pytest.raises(ValueError):
        sa.set_prefs("u1", enabled=True, sessions=["london"], minutes_before=7)
    p = sa.set_prefs(
        "u1", enabled=True, sessions=["NewYork", "london", "x"], minutes_before=15
    )
    assert p["sessions"] == ["london", "newyork"]


def test_due_once_per_day_and_not_on_weekends(monkeypatch):
    sent = []
    monkeypatch.setattr(sa, "_deliver", lambda uid, t, _b: sent.append((uid, t)))
    monkeypatch.setattr(sa, "_news_today", lambda _now: 2)
    sa.set_prefs("u1", enabled=True, sessions=["london"], minutes_before=15)
    # Wed 14 Jan 2026: London opens 08:00 UTC, reminder 07:45.
    assert sa.run_once(now=datetime(2026, 1, 14, 7, 40, tzinfo=UTC)) == 0
    assert sa.run_once(now=datetime(2026, 1, 14, 7, 46, tzinfo=UTC)) == 1
    assert sa.run_once(now=datetime(2026, 1, 14, 7, 47, tzinfo=UTC)) == 0
    assert sent == [("u1", "London opens in 15 min")]
    # Saturday: nothing.
    assert sa.run_once(now=datetime(2026, 1, 17, 7, 46, tzinfo=UTC)) == 0


def test_format_mentions_news():
    title, body = sa.format_alert("newyork", 0, 1)
    assert title == "New York opens now"
    assert "1 high-impact USD event today" in body
