from datetime import UTC, datetime, timedelta

from app.application.services import signal_channel as sc

NOW = datetime(2026, 12, 30, 20, tzinfo=UTC)


def _sig(i, status="RUNNING", mins=10, **kw):
    base = {
        "id": f"H1-{i}",
        "side": "SELL",
        "timeframe": "H1",
        "published_at": (NOW - timedelta(minutes=mins)).isoformat(),
        "entry": 3516.79,
        "stop_loss": 3544.19,
        "take_profit": 3461.99,
        "risk_pips": 274.0,
        "target_pips": 548.0,
        "status": status,
        "max_favourable_pips": 0.0,
        "breakout_level": 3519.0,
        "result_pips": None,
        "result_r": None,
        "exit_price": None,
    }
    base.update(kw)
    return base


def test_new_signal_posted_once_and_only_when_none_open():
    board = {"history": [_sig(2), _sig(1, mins=20)]}
    assert sc.plan_actions(board, {}, NOW) == [("new", board["history"][0])]
    posts = {
        "H1-2": {"signal_id": "H1-2", "status": "RUNNING", "breakeven_sent": False}
    }
    assert sc.plan_actions(board, posts, NOW) == []
    old = {"history": [_sig(3, mins=120)]}
    assert sc.plan_actions(old, {}, NOW) == []


def test_breakeven_then_result_replies():
    posts = {
        "H1-1": {"signal_id": "H1-1", "status": "RUNNING", "breakeven_sent": False}
    }
    be = {"history": [_sig(1, max_favourable_pips=280.0)]}
    assert sc.plan_actions(be, posts, NOW)[0][0] == "breakeven"
    win = {
        "history": [
            _sig(1, status="WIN", result_pips=548.0, result_r=2.0, exit_price=3461.99)
        ]
    }
    kind, sig = sc.plan_actions(win, posts, NOW)[0]
    assert kind == "result" and "TAKE PROFIT HIT" in sc.format_result(sig)


def test_templates_are_clean():
    text = sc.format_new(_sig(1))
    assert "GOLD SELL SIGNAL" in text and "Entry: 3,516.79" in text
    assert "1:2.0" in text and "quantforg.com/signals" in text
    assert "STOP LOSS HIT" in sc.format_result(
        _sig(1, status="LOSS", result_pips=-274.0, result_r=-1.0)
    )
