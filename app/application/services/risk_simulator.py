"""Customer risk simulator: what a risk % means for THIS account size.

Monte Carlo over the 2R core's 2-year backtest trade list (bar data, spread
and slippage included, no commission/swap), one-year paths, real 0.01-lot
minimum (a trade whose one-lot risk does not fit the budget is skipped).
Historical simulation, not a forecast.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.domain.institutional_trading.trend_following.monte_carlo import (
    MCConfig,
    simulate,
)

_DATA = (
    Path(__file__).resolve().parents[2]
    / "domain/institutional_trading/trend_following/data/core_2r_trades.json"
)


@lru_cache(maxsize=1)
def _trades() -> dict[str, Any]:
    return dict(json.loads(_DATA.read_text()))


def _median(values: list[float]) -> float:
    s = sorted(values)
    return s[len(s) // 2]


@lru_cache(maxsize=256)
def run(equity: float, risk_pct: float, daily_stop_pct: float) -> dict[str, Any]:
    data = _trades()
    rs: list[float] = data["r"]
    min_risk: list[float] = data["min_lot_risk_usd"]
    days: list[str] = data["day"]
    cfg = MCConfig(
        risk_pct=risk_pct,
        start_equity=equity,
        trades_per_path=740,
        paths=400,
        daily_stop_pct=daily_stop_pct,
        seed=11,
    )
    mc = simulate(rs, cfg, day_labels=days, min_risk_by_trade=min_risk)
    budget = equity * risk_pct / 100
    fits = sum(1 for x in min_risk if x <= budget) / len(min_risk)
    typical = _median(min_risk)
    return {
        "inputs": {
            "equity": equity,
            "risk_pct": risk_pct,
            "daily_stop_pct": daily_stop_pct,
        },
        "risk_per_trade_usd": round(budget, 2),
        "typical_min_lot_risk_usd": round(typical, 2),
        "share_of_signals_tradable": round(fits, 3),
        "equity_needed_for_typical_signal": round(typical / (risk_pct / 100), 0),
        "one_year": {
            "trades_taken_avg": mc["avg_trades_taken"],
            "end_equity_median": mc["final_equity"]["median"],
            "end_equity_bad_5pct": mc["final_equity"]["p5"],
            "end_equity_good_5pct": mc["final_equity"]["p95"],
            "prob_ending_below_start": mc["prob_loss"],
            "max_drawdown_median_pct": mc["max_drawdown_pct"]["median"],
            "max_drawdown_bad_5pct": mc["max_drawdown_pct"]["p95"],
            "prob_drawdown_over_30pct": mc["prob_drawdown_over_30pct"],
            "prob_losing_half": mc["prob_depletion"],
            "longest_losing_streak_bad_5pct": mc["longest_losing_streak"]["p95"],
        },
        "method": (
            "Historical simulation: 400 one-year paths drawn from the robot's "
            "2-year backtest (1,474 trades, bar data, spread and slippage "
            "included). One 0.01 lot is the broker minimum; signals it cannot "
            "fit are skipped. Not a forecast and not a promise."
        ),
    }
