from datetime import UTC, datetime

from app.application.services import weekly_email as we


def test_unsubscribe_token_roundtrip():
    tok = we.unsubscribe_token("abc")
    assert we.verify_unsubscribe("abc", tok)
    assert not we.verify_unsubscribe("abd", tok)


def test_compose_quiet_week_and_busy_week():
    now = datetime(2026, 12, 28, 7, tzinfo=UTC)
    subj, body = we.compose(
        name="Ana", perf={"last_7_days": {"trades": 0}}, user_id="u", now=now
    )
    assert (
        "28 Dec" in subj and "no trades" in body and "Stop these weekly emails" in body
    )
    _, body = we.compose(
        name="<b>x</b>",
        perf={"last_7_days": {"trades": 3, "wins": 2, "net_pnl_usd": 41.5}},
        user_id="u",
        now=now,
    )
    assert "<b>3</b> gold trades" in body and "$41.50" in body
    assert "&lt;b&gt;x&lt;/b&gt;" in body  # name escaped
    assert "not financial advice" in body


def test_disabled_by_default(monkeypatch):
    from app.application.services import trend_settings_store as tss

    tss.reset_trend_settings_store_for_tests()
    monkeypatch.delenv("QF_WEEKLY_EMAIL", raising=False)
    assert we.enabled() is False
