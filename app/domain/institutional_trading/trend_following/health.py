"""Strategy Health: rolling performance of one strategy's closed trades.

Rules (QuantForg 2.0):
* fewer than ``MIN_TRADES`` closed trades -> INSUFFICIENT_DATA
* profit factor below 1.0 over the last ``WINDOW`` trades, or a drawdown of
  more than ``MAX_DRAWDOWN_PCT`` at 1% risk per trade -> PAUSE (shadow only)
* profit factor below ``WATCH_PF`` -> WATCH
* otherwise -> ACTIVE
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any

WINDOW = 50
MIN_TRADES = 20
WATCH_PF = 1.20
MAX_DRAWDOWN_PCT = 15.0
RISK_PCT = 1.0


def strategy_health(
    r_multiples: Sequence[float], *, window: int = WINDOW
) -> dict[str, Any]:
    """Metrics and status over the most recent ``window`` trades (oldest first)."""
    rs = [float(r) for r in r_multiples][-window:]
    n = len(rs)
    wins = sum(r for r in rs if r > 0)
    losses = -sum(r for r in rs if r < 0)
    pf = (wins / losses) if losses > 0 else (None if wins == 0 else float("inf"))
    equity = peak = 100.0
    max_dd = 0.0
    for r in rs:
        equity *= 1.0 + RISK_PCT / 100.0 * r
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak * 100.0)
    if n < MIN_TRADES:
        status = "INSUFFICIENT_DATA"
    elif (pf is not None and pf < 1.0) or max_dd > MAX_DRAWDOWN_PCT:
        status = "PAUSE"
    elif pf is not None and pf < WATCH_PF:
        status = "WATCH"
    else:
        status = "ACTIVE"
    return {
        "trades": n,
        "window": window,
        "win_pct": round(100.0 * sum(1 for r in rs if r > 0) / n, 1) if n else None,
        "profit_factor": (
            None if pf is None else ("inf" if pf == float("inf") else round(pf, 2))
        ),
        "avg_r": round(sum(rs) / n, 3) if n else None,
        "net_r": round(sum(rs), 2),
        "max_drawdown_pct_at_1pct": round(max_dd, 1),
        "status": status,
    }


# -- loss protection (2026-12-22 study, M15 live rules at 2% risk) ---------
# Baseline 237R / max DD 46.9%; with both rules below 278R / max DD 28.1%,
# better in 4 of 5 half-years.
LOSS_STREAK = 3
LOSS_STREAK_PAUSE_HOURS = 12
EQUITY_MA_TRADES = 30
EQUITY_MA_SCALE = 0.5


def loss_streak_cooldown_until(
    closed: Sequence[tuple[datetime, float]],
    *,
    streak: int = LOSS_STREAK,
    pause_hours: int = LOSS_STREAK_PAUSE_HOURS,
) -> datetime | None:
    """End of the current cooldown, or None.

    Walks closed trades oldest first: ``streak`` losses in a row start a pause
    of ``pause_hours`` from the last loss; the count then restarts (trades
    closed inside a pause do not count).
    """
    until: datetime | None = None
    run = 0
    for closed_at, r in closed:
        if until is not None and closed_at < until:
            continue
        run = run + 1 if r < 0 else 0
        if run >= streak:
            until = closed_at + timedelta(hours=pause_hours)
            run = 0
    return until


def equity_curve_scale(
    r_multiples: Sequence[float],
    *,
    look: int = EQUITY_MA_TRADES,
    scale: float = EQUITY_MA_SCALE,
) -> float:
    """``scale`` while the strategy's cumulative R is below its moving average
    over the last ``look`` closed trades, else 1.0."""
    if len(r_multiples) < look:
        return 1.0
    cum: list[float] = []
    total = 0.0
    for r in r_multiples:
        total += float(r)
        cum.append(total)
    window = cum[-look:]
    return scale if cum[-1] < sum(window) / len(window) else 1.0
