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


# -- Strategy Health v2 (2026-12-22) ----------------------------------------
# Segments: rolling window, timeframe, session, regime. Every segment reports
# sample size and a 95% interval for mean R; a status needs MIN_TRADES.
# Lifecycle (stateless, so it survives restarts; derived from closed trades):
#   ACTIVE    -> normal risk
#   WATCH     -> PF below WATCH_PF over the window: risk x WATCH_SCALE
#   PAUSE     -> PF < 1 or DD > MAX_DRAWDOWN_PCT: no new entries until
#                COOLDOWN_DAYS after the last closed trade
#   PROBATION -> pause condition still true but the cooldown has passed: one
#                trade at a time at risk x PROBATION_SCALE; each new result
#                re-evaluates (back to ACTIVE when the window recovers, or to
#                PAUSE again for another cooldown)
WATCH_SCALE = 0.5
PROBATION_SCALE = 0.5
COOLDOWN_DAYS = 5

SESSIONS = (
    ("ASIA", range(0, 7)),
    ("LONDON", range(7, 12)),
    ("NEW_YORK", range(12, 17)),
    ("LATE", range(17, 24)),
)


def session_of(hour: int) -> str:
    for name, hours in SESSIONS:
        if hour in hours:
            return name
    return "LATE"


def _mean_ci(rs: Sequence[float]) -> tuple[float | None, float | None]:
    n = len(rs)
    if n < 2:
        return None, None
    mean = sum(rs) / n
    var = sum((r - mean) ** 2 for r in rs) / (n - 1)
    half = 1.96 * (var / n) ** 0.5
    return round(mean - half, 3), round(mean + half, 3)


def segment_stats(rs: Sequence[float]) -> dict[str, Any]:
    rs = [float(r) for r in rs]
    n = len(rs)
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r < 0]
    gross_w, gross_l = sum(wins), -sum(losses)
    pf = (gross_w / gross_l) if gross_l > 0 else None
    run = worst = 0
    for r in rs:
        run = run + 1 if r < 0 else 0
        worst = max(worst, run)
    current = 0
    for r in reversed(rs):
        if r < 0:
            current += 1
        else:
            break
    lo, hi = _mean_ci(rs)
    equity = peak = 100.0
    max_dd = 0.0
    for r in rs:
        equity *= 1.0 + RISK_PCT / 100.0 * r
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak * 100.0)
    return {
        "trades": n,
        "win_pct": round(100.0 * len(wins) / n, 1) if n else None,
        "profit_factor": None if pf is None else round(pf, 2),
        "expectancy_r": round(sum(rs) / n, 3) if n else None,
        "expectancy_ci95": [lo, hi],
        "avg_win_r": round(gross_w / len(wins), 3) if wins else None,
        "avg_loss_r": round(-gross_l / len(losses), 3) if losses else None,
        "net_r": round(sum(rs), 2),
        "max_drawdown_pct_at_1pct": round(max_dd, 1),
        "max_consecutive_losses": worst,
        "current_consecutive_losses": current,
        "enough_data": n >= MIN_TRADES,
    }


def health_lifecycle(
    closed: Sequence[tuple[datetime, float]],
    *,
    now: datetime,
    window: int = WINDOW,
    cooldown_days: int = COOLDOWN_DAYS,
) -> dict[str, Any]:
    """Status, risk scale and whether new entries are allowed."""
    base = strategy_health([r for _, r in closed], window=window)
    status = base["status"]
    scale = 1.0
    allow = True
    resume_at: datetime | None = None
    if status == "WATCH":
        scale = WATCH_SCALE
    elif status == "PAUSE":
        last = max((t for t, _ in closed), default=None)
        resume_at = (last + timedelta(days=cooldown_days)) if last else None
        if resume_at is not None and now >= resume_at:
            status, scale = "PROBATION", PROBATION_SCALE
        else:
            allow = False
    return {
        **base,
        "status": status,
        "risk_scale": scale,
        "entries_allowed": allow,
        "resume_at": resume_at.isoformat() if resume_at else None,
    }


def health_report(
    rows: Sequence[dict[str, Any]],
    *,
    now: datetime,
    window: int = WINDOW,
    cooldown_days: int = COOLDOWN_DAYS,
) -> dict[str, Any]:
    """Full Strategy Health from closed journal rows (oldest first).

    A row needs ``closed_at`` and ``r_multiple``; optional ``timeframe``,
    ``opened_at``, ``regime``, ``spread_at_entry``, ``slippage``.
    """
    closed = [
        r
        for r in rows
        if r.get("closed_at") is not None and r.get("r_multiple") is not None
    ]
    closed.sort(key=lambda r: r["closed_at"])
    history = [(r["closed_at"], float(r["r_multiple"])) for r in closed]
    life = health_lifecycle(
        history, now=now, window=window, cooldown_days=cooldown_days
    )

    def by(key_fn: Any) -> dict[str, Any]:
        groups: dict[str, list[float]] = {}
        for r in closed:
            groups.setdefault(str(key_fn(r)), []).append(float(r["r_multiple"]))
        return {k: segment_stats(v) for k, v in sorted(groups.items())}

    spreads = [
        float(r["spread_at_entry"])
        for r in closed
        if r.get("spread_at_entry") is not None
    ]
    slips = [float(r["slippage"]) for r in closed if r.get("slippage") is not None]
    alerts: list[str] = []
    if life["status"] in {"PAUSE", "PROBATION"}:
        alerts.append(f"STRATEGY_{life['status']}")
    if life["status"] == "WATCH":
        alerts.append("STRATEGY_WATCH_RISK_REDUCED")
    roll = segment_stats([r for _, r in history][-window:])
    if roll["current_consecutive_losses"] >= LOSS_STREAK:
        alerts.append("LOSS_STREAK")
    if slips and len(slips) >= 10 and sum(slips) / len(slips) > 0.30:
        alerts.append("SLIPPAGE_HIGH")
    return {
        "lifecycle": life,
        "rolling": roll,
        "all_time": segment_stats([r for _, r in history]),
        "by_timeframe": by(lambda r: r.get("timeframe") or "?"),
        "by_session": by(
            lambda r: session_of(r["opened_at"].hour) if r.get("opened_at") else "?"
        ),
        "by_regime": by(lambda r: r.get("regime") or "UNKNOWN"),
        "by_news": by(lambda r: r.get("news_window") or "UNKNOWN"),
        "execution": {
            "avg_spread_at_entry": (
                round(sum(spreads) / len(spreads), 3) if spreads else None
            ),
            "avg_slippage_usd_per_oz": (
                round(sum(slips) / len(slips), 3) if slips else None
            ),
            "measured_trades": len(slips),
        },
        "alerts": alerts,
        "rules": {
            "min_trades_for_status": MIN_TRADES,
            "window": window,
            "watch_pf": WATCH_PF,
            "pause": f"PF < 1 or DD > {MAX_DRAWDOWN_PCT}% at 1% risk",
            "cooldown_days": cooldown_days,
            "watch_scale": WATCH_SCALE,
            "probation_scale": PROBATION_SCALE,
        },
    }
