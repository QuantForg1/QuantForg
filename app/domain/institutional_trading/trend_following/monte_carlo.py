"""Reproducible Monte Carlo risk analysis on trade-level R multiples.

Pure Python (seeded ``random.Random``) so the backend can run it on the live
journal as well as research data. Two resampling modes:

* ``iid``   - trades drawn with replacement (ignores clustering)
* ``block`` - consecutive blocks of trades (keeps streaks / regimes)

Sizing is fractional: each trade risks ``risk_pct`` of current equity, with
an optional daily loss stop (``daily_stop_pct``) when day labels are given,
an optional degradation (every R shifted by ``degrade_r``) and an optional
minimum dollar risk per trade (``min_risk_usd``, e.g. one 0.01 lot): a trade
whose budget is below it is skipped, as the live robot does by default.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MCConfig:
    risk_pct: float = 1.0
    start_equity: float = 1000.0
    trades_per_path: int | None = None  # default = len(sample)
    paths: int = 2000
    mode: str = "block"
    block: int = 20
    daily_stop_pct: float | None = None
    degrade_r: float = 0.0
    min_risk_usd: float = 0.0
    ruin_pct: float = 50.0  # "capital depletion" = equity below this % of start
    seed: int = 7


def _pct(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    k = (len(s) - 1) * q / 100.0
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _draw_indices(
    rng: random.Random, n_src: int, n_out: int, cfg: MCConfig
) -> list[int]:
    if cfg.mode == "iid" or n_src <= cfg.block:
        return [rng.randrange(n_src) for _ in range(n_out)]
    out: list[int] = []
    while len(out) < n_out:
        start = rng.randrange(n_src - cfg.block + 1)
        out.extend(range(start, start + cfg.block))
    return out[:n_out]


def simulate(
    r_multiples: Sequence[float],
    cfg: MCConfig,
    *,
    day_labels: Sequence[Any] | None = None,
    min_risk_by_trade: Sequence[float] | None = None,
) -> dict[str, Any]:
    """``min_risk_by_trade``: dollar risk of one minimum lot for each sample
    trade (depends on its stop distance); overrides ``cfg.min_risk_usd``."""
    rs = [float(r) for r in r_multiples]
    if len(rs) < 30:
        return {"status": "INSUFFICIENT_DATA", "trades": len(rs), "min_trades": 30}
    n_out = cfg.trades_per_path or len(rs)
    rng = random.Random(cfg.seed)  # noqa: S311 - reproducible simulation
    finals: list[float] = []
    dds: list[float] = []
    streaks: list[int] = []
    recov: list[int] = []
    taken: list[int] = []
    ruined = 0
    for _ in range(cfg.paths):
        idx = _draw_indices(rng, len(rs), n_out, cfg)
        eq = peak = cfg.start_equity
        max_dd = 0.0
        run = best_run = 0
        longest_rec = 0
        under_since: int | None = None
        day = None
        day_start = eq
        n_taken = 0
        hit_ruin = False
        for t, i in enumerate(idx):
            if day_labels is not None:
                d = day_labels[i]
                if d != day:
                    day, day_start = d, eq
                if (
                    cfg.daily_stop_pct is not None
                    and (day_start - eq) / day_start * 100.0 >= cfg.daily_stop_pct
                ):
                    continue
            budget = eq * cfg.risk_pct / 100.0
            floor = (
                min_risk_by_trade[i]
                if min_risk_by_trade is not None
                else cfg.min_risk_usd
            )
            if budget < floor:
                continue  # broker minimum lot does not fit the budget: skip
            r = rs[i] + cfg.degrade_r
            eq += budget * r
            n_taken += 1
            run = run + 1 if r < 0 else 0
            best_run = max(best_run, run)
            if eq >= peak:
                if under_since is not None:
                    longest_rec = max(longest_rec, t - under_since)
                    under_since = None
                peak = eq
            else:
                if under_since is None:
                    under_since = t
                dd = (peak - eq) / peak * 100.0
                max_dd = max(max_dd, dd)
            if eq <= cfg.start_equity * cfg.ruin_pct / 100.0:
                hit_ruin = True
        if under_since is not None:
            longest_rec = max(longest_rec, len(idx) - under_since)
        finals.append(eq)
        dds.append(max_dd)
        streaks.append(best_run)
        recov.append(longest_rec)
        taken.append(n_taken)
        ruined += int(hit_ruin)
    p = cfg.paths
    return {
        "status": "OK",
        "config": cfg.__dict__,
        "sample_trades": len(rs),
        "sample_avg_r": round(sum(rs) / len(rs), 4),
        "trades_per_path": n_out,
        "avg_trades_taken": round(sum(taken) / p, 1),
        "final_equity": {
            "p5": round(_pct(finals, 5), 0),
            "median": round(_pct(finals, 50), 0),
            "p95": round(_pct(finals, 95), 0),
        },
        "prob_loss": round(sum(1 for f in finals if f < cfg.start_equity) / p, 3),
        "max_drawdown_pct": {
            "median": round(_pct(dds, 50), 1),
            "p95": round(_pct(dds, 95), 1),
            "p99": round(_pct(dds, 99), 1),
        },
        "prob_drawdown_over_30pct": round(sum(1 for d in dds if d > 30) / p, 3),
        "prob_depletion": round(ruined / p, 4),
        "longest_losing_streak": {
            "median": _pct([float(s) for s in streaks], 50),
            "p95": _pct([float(s) for s in streaks], 95),
        },
        "longest_underwater_trades": {
            "median": _pct([float(r) for r in recov], 50),
            "p95": _pct([float(r) for r in recov], 95),
        },
    }
