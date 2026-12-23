"""Monthly walk-forward check of the trend strategy's two main parameters.

Re-tests the breakout length and the stop multiple on recent bars and
compares them with the live settings on data the choice never saw. It only
REPORTS: nothing here changes a live setting. Bar-based approximation of the
live engine (same EMA50/200 regime, trend-strength filter, closed-bar
breakout, 2R target, next-bar entry, stop checked first inside a bar).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.domain.institutional_trading.trend_following.engine import (
    BREAKOUT_BARS,
    EMA_FAST,
    EMA_SLOW,
    MIN_TREND_SEPARATION_ATR,
    STOP_ATR,
    TARGET_R,
    Bar,
    atr,
    ema,
)

BREAKOUT_GRID = (10, 20, 30, 40)
STOP_GRID = (1.5, 2.0, 2.5)
COST_PER_SIDE = 0.25  # half a typical spread + slippage, in dollars


@dataclass(frozen=True)
class Result:
    breakout: int
    stop_atr: float
    trades: int
    total_r: float
    avg_r: float
    profit_factor: float | None
    max_dd_r: float


def simulate(
    bars: Sequence[Bar],
    *,
    breakout: int,
    stop_atr: float,
    timeframe: str = "H1",
    start: int = 0,
    end: int | None = None,
) -> list[float]:
    """R multiple of each trade whose signal bar lies in [start, end)."""
    end = len(bars) - 1 if end is None else min(end, len(bars) - 1)
    closes = [b.close for b in bars]
    fast, slow, a = ema(closes, EMA_FAST), ema(closes, EMA_SLOW), atr(bars)
    sep = MIN_TREND_SEPARATION_ATR.get(timeframe, 0.0)
    out: list[float] = []
    i = max(start, EMA_SLOW + 10, breakout)
    while i < end:
        ai = a[i]
        if ai <= 0 or abs(fast[i] - slow[i]) < sep * ai:
            i += 1
            continue
        window = bars[i - breakout : i]
        hi = max(b.high for b in window)
        lo = min(b.low for b in window)
        side = 0
        if fast[i] > slow[i] and bars[i].close > hi:
            side = 1
        elif fast[i] < slow[i] and bars[i].close < lo:
            side = -1
        if side == 0:
            i += 1
            continue
        risk = stop_atr * ai
        entry = bars[i + 1].open + side * COST_PER_SIDE
        stop = entry - side * risk
        target = entry + side * risk * TARGET_R
        r = None
        j = i + 1
        while j < len(bars):
            b = bars[j]
            if (side == 1 and b.low <= stop) or (side == -1 and b.high >= stop):
                r = -1.0 - COST_PER_SIDE / risk
                break
            if (side == 1 and b.high >= target) or (side == -1 and b.low <= target):
                r = TARGET_R - COST_PER_SIDE / risk
                break
            j += 1
        if r is None:
            break  # still open at the end of the data
        out.append(r)
        i = j + 1
    return out


def summarize(rs: Sequence[float], breakout: int, stop_atr: float) -> Result:
    wins = sum(r for r in rs if r > 0)
    losses = -sum(r for r in rs if r < 0)
    eq = peak = dd = 0.0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    n = len(rs)
    return Result(
        breakout=breakout,
        stop_atr=stop_atr,
        trades=n,
        total_r=round(sum(rs), 2),
        avg_r=round(sum(rs) / n, 3) if n else 0.0,
        profit_factor=round(wins / losses, 2) if losses > 0 else None,
        max_dd_r=round(dd, 2),
    )


def walk_forward(bars: Sequence[Bar], *, timeframe: str = "H1") -> dict[str, Any]:
    """Two anchored folds: choose on the past, score on the next quarter."""
    n = len(bars)
    if n < EMA_SLOW + 600:
        return {"status": "INSUFFICIENT_DATA", "bars": n}
    folds = [(0, n // 2, n // 2, (3 * n) // 4), (0, (3 * n) // 4, (3 * n) // 4, n)]
    fold_rows: list[dict[str, Any]] = []
    beats = 0
    for tr0, tr1, te0, te1 in folds:
        scored = []
        for b in BREAKOUT_GRID:
            for s in STOP_GRID:
                rs = simulate(
                    bars,
                    breakout=b,
                    stop_atr=s,
                    timeframe=timeframe,
                    start=tr0,
                    end=tr1,
                )
                scored.append((sum(rs), len(rs), b, s))
        scored = [x for x in scored if x[1] >= 20] or scored
        _, _, best_b, best_s = max(scored)
        best = summarize(
            simulate(
                bars,
                breakout=best_b,
                stop_atr=best_s,
                timeframe=timeframe,
                start=te0,
                end=te1,
            ),
            best_b,
            best_s,
        )
        live = summarize(
            simulate(
                bars,
                breakout=BREAKOUT_BARS,
                stop_atr=STOP_ATR,
                timeframe=timeframe,
                start=te0,
                end=te1,
            ),
            BREAKOUT_BARS,
            STOP_ATR,
        )
        if (best.breakout, best.stop_atr) != (BREAKOUT_BARS, STOP_ATR) and (
            best.total_r > live.total_r + 5 and best.max_dd_r <= live.max_dd_r
        ):
            beats += 1
        fold_rows.append(
            {
                "train_bars": [tr0, tr1],
                "test_bars": [te0, te1],
                "chosen_on_train": best.__dict__,
                "live_settings_on_test": live.__dict__,
            }
        )
    full = summarize(
        simulate(bars, breakout=BREAKOUT_BARS, stop_atr=STOP_ATR, timeframe=timeframe),
        BREAKOUT_BARS,
        STOP_ATR,
    )
    if beats == len(folds):
        verdict = "REVIEW: an alternative beat the live settings on both test folds"
    else:
        verdict = "KEEP: the live settings were not clearly beaten out of sample"
    return {
        "status": "OK",
        "timeframe": timeframe,
        "bars": n,
        "first_bar": bars[0].open_time.isoformat(),
        "last_bar": bars[-1].open_time.isoformat(),
        "live_settings": {"breakout": BREAKOUT_BARS, "stop_atr": STOP_ATR},
        "live_settings_full_window": full.__dict__,
        "folds": fold_rows,
        "verdict": verdict,
        "note": (
            "Report only. Bar-based approximation with a fixed cost of "
            f"${COST_PER_SIDE:.2f} per side; nothing is changed automatically."
        ),
    }
