import pytest

from app.application.services import trend_settings_store as tss


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    tss.reset_trend_settings_store_for_tests()
    monkeypatch.delenv("QF_TREND_TRAIL_ATR", raising=False)
    yield
    tss.reset_trend_settings_store_for_tests()


def test_admin_value_overrides_env(monkeypatch):
    monkeypatch.setenv("QF_TREND_TRAIL_ATR", "3")
    assert tss.trend_setting("QF_TREND_TRAIL_ATR") == "3"
    tss.get_trend_settings_store().set("QF_TREND_TRAIL_ATR", "2", by="owner")
    assert tss.trend_setting("QF_TREND_TRAIL_ATR") == "2"
    tss.get_trend_settings_store().set("QF_TREND_TRAIL_ATR", None, by="owner")
    assert tss.trend_setting("QF_TREND_TRAIL_ATR") == "3"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("QF_TREND_EXTRA_TIMEFRAMES", "H4"),
        ("QF_TREND_TRADING_HOURS_UTC", "seven"),
        ("QF_TREND_TRAIL_ATR", "50"),
        ("QF_TREND_LOSS_PAUSE", "maybe"),
        ("QF_LIVE_STRATEGY", "trend"),
    ],
)
def test_invalid_values_rejected(key, value):
    with pytest.raises(ValueError):
        tss.get_trend_settings_store().set(key, value, by="owner")


def test_describe_lists_every_setting():
    rows = tss.get_trend_settings_store().describe()
    assert {r["key"] for r in rows} == set(tss.SETTINGS)
    assert all(r["source"] == "env" for r in rows)


def test_executor_reads_admin_timeframes():
    from app.application.services.trend_live_executor import extra_timeframes

    tss.get_trend_settings_store().set("QF_TREND_EXTRA_TIMEFRAMES", "M5,H1", by="o")
    assert extra_timeframes() == {"M5", "H1"}
