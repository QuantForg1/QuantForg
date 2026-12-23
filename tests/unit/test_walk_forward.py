import math
from datetime import UTC, datetime, timedelta

from app.application.services import trend_research_job as job
from app.domain.institutional_trading.trend_following.engine import Bar
from app.domain.institutional_trading.trend_following.walk_forward import (
    simulate,
    walk_forward,
)


def _bars(n=1600):
    t0 = datetime(2026, 1, 1, tzinfo=UTC)
    out = []
    p = 2000.0
    for i in range(n):
        drift = 0.6 if (i // 300) % 2 == 0 else -0.6
        o = p
        c = p + drift + 3 * math.sin(i / 7)
        out.append(Bar(t0 + timedelta(hours=i), o, max(o, c) + 2, min(o, c) - 2, c))
        p = c
    return out


def test_simulate_returns_r_multiples():
    rs = simulate(_bars(), breakout=20, stop_atr=2.0)
    assert rs
    assert all(-1.5 < r < 2.1 for r in rs)


def test_walk_forward_report_shape_and_verdict():
    rep = walk_forward(_bars())
    assert rep["status"] == "OK"
    assert len(rep["folds"]) == 2
    assert rep["verdict"].startswith(("KEEP", "REVIEW"))
    assert "nothing is changed" in rep["note"]


def test_insufficient_data():
    assert walk_forward(_bars(300))["status"] == "INSUFFICIENT_DATA"


def test_job_stores_and_reports_due():
    job._MEMORY.clear()
    assert job.due()
    rep = job.run_walk_forward(fetch=lambda _tf, _n: _bars())
    assert rep["status"] == "OK"
    assert job.latest_report()["verdict"] == rep["verdict"]
    assert not job.due()
