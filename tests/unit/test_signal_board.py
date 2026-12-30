from datetime import UTC, datetime, timedelta

from app.application.services import signal_board as sb
from app.domain.institutional_trading.trend_following.engine import Bar


def _bars(n, start, minutes, base=2000.0, step=0.6):
    out = []
    t = start
    p = base
    for _ in range(n):
        o = p
        p = p + step
        out.append(Bar(t, o, max(o, p) + 0.3, min(o, p) - 0.3, p))
        t += timedelta(minutes=minutes)
    return out


def test_walk_win_loss_running():
    t = datetime(2026, 1, 1, tzinfo=UTC)
    up = [Bar(t, 100, 106, 99.5, 105)]
    assert sb._walk(1, 100.0, 98.0, 104.0, up)[0] == "WIN"
    down = [Bar(t, 100, 100.5, 97, 97.5)]
    st, px, _, _ = sb._walk(1, 100.0, 98.0, 104.0, down)
    assert st == "LOSS" and px == 98.0
    assert (
        sb._walk(-1, 100.0, 102.0, 96.0, [Bar(t, 100, 101, 99, 99.5)])[0] == "RUNNING"
    )


def test_live_and_stats():
    sig = {
        "side": "SELL",
        "entry": 100.0,
        "stop_loss": 102.0,
        "take_profit": 96.0,
        "status": "RUNNING",
    }
    live = sb._live(sig, 99.0)
    assert live["floating_pips"] == 10.0 and live["floating_r"] == 0.5
    stats = sb._stats(
        [
            {"status": "WIN", "result_pips": 40.0, "result_r": 2.0},
            {"status": "LOSS", "result_pips": -20.0, "result_r": -1.0},
            {"status": "RUNNING", "result_pips": None, "result_r": None},
        ]
    )
    assert stats["win_rate"] == 50.0 and stats["net_pips"] == 20.0
    assert stats["profit_factor"] == 2.0 and stats["running"] == 1


def test_board_from_trending_bars_has_signals(monkeypatch):
    monkeypatch.setattr(sb, "_quality_on", lambda: False)
    now = datetime(2026, 3, 2, 12, tzinfo=UTC)
    h1 = _bars(400, now - timedelta(hours=400), 60)
    m15 = _bars(320, now - timedelta(minutes=15 * 320), 15, base=2100, step=0.2)
    board = sb.board_from_bars(m15, h1, now, h1[-1].close)
    assert board["symbol"] == "XAUUSD"
    assert isinstance(board["history"], list)
    for s in board["history"]:
        assert s["status"] in {"WIN", "LOSS", "RUNNING"}
        assert s["side"] in {"BUY", "SELL"}


def test_reasons_explain_the_signal():
    sig = {
        "side": "SELL",
        "timeframe": "M15",
        "signal_close": 3520.0,
        "breakout_level": 3522.5,
        "atr": 5.0,
        "risk_pips": 100.0,
        "target_pips": 200.0,
        "confirmed_by_h1": True,
        "quality_filter": True,
    }
    out = sb.reasons(sig, "DOWN")
    titles = " ".join(r["title"] for r in out)
    assert "down-trend" in titles and "20-bar low" in titles
    assert "Confirmed by the H1 trend" in titles
    assert "100 pips" in out[-1]["detail"]
