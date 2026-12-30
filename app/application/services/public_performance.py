"""Public, audited track record built from closed live trades (read-only).

Shows every closed trade outcome (wins AND losses) with no filtering. Only
aggregate results and per-trade result in R are exposed: no ticket numbers,
account ids, prices or broker details.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from app.application.services.edge_ledger import (
    _dec,
    _when,
    fetch_closed_rows,
    is_gold_symbol,
)

_RECENT = 30


def _summ(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pnls = [p for r in rows if (p := _dec(r.get("pnl"))) is not None]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    gross_win = sum(wins, Decimal(0))
    gross_loss = -sum(losses, Decimal(0))
    rs = [x for r in rows if (x := _dec(r.get("r_multiple"))) is not None]
    n = len(pnls)
    return {
        "trades": n,
        "wins": len(wins),
        "losses": len(losses),
        "breakeven": n - len(wins) - len(losses),
        "win_rate_pct": round(len(wins) / n * 100, 1) if n else None,
        "net_pnl_usd": float(sum(pnls, Decimal(0))),
        "profit_factor": (
            round(float(gross_win / gross_loss), 2) if gross_loss > 0 else None
        ),
        "avg_r": round(float(sum(rs, Decimal(0)) / len(rs)), 2) if rs else None,
    }


def _equity_curve(rows: list[dict[str, Any]], limit: int = 200) -> list[dict[str, Any]]:
    """Cumulative R after each closed trade (oldest to newest, last ``limit``)."""
    ordered = sorted(
        (r for r in rows if _dec(r.get("r_multiple")) is not None),
        key=lambda r: str(r["opened_at"]),
    )
    total = Decimal(0)
    points: list[dict[str, Any]] = []
    for r in ordered:
        total += _dec(r.get("r_multiple")) or Decimal(0)
        points.append({"t": str(r["opened_at"]), "cum_r": round(float(total), 2)})
    return points[-limit:]


def _live_rules() -> dict[str, Any] | None:
    """The risk rules the robot is enforcing right now (read from live policy)."""
    try:
        from app.domain.institutional_trading import runtime_policy as rp

        return {
            "max_lot": str(rp.active_max_lot()),
            "max_open_positions": rp.active_max_open_positions(),
            "daily_loss_stop_pct": str(rp.active_daily_loss_pct()),
            "max_spread": str(rp.active_max_spread()),
            "min_reward_risk": str(rp.active_min_reward_risk()),
            "stop_atr_multiplier": str(rp.active_stop_atr_multiplier()),
            "stop_loss_required": True,
            "martingale_or_grid": False,
        }
    except Exception:
        return None


def _verified_url() -> str | None:
    try:
        from app.application.services.trend_settings_store import trend_setting

        url = (trend_setting("QF_VERIFIED_TRACK_URL") or "").strip()
        return url or None
    except Exception:
        return None


def _record(rows: list[dict[str, Any]], *, now: datetime) -> dict[str, Any]:
    """Results of one kind of account (demo or real), never both."""

    def since(days: int) -> list[dict[str, Any]]:
        start = now - timedelta(days=days)
        return [r for r in rows if (_when(r["opened_at"]) or now) >= start]

    recent = sorted(rows, key=lambda r: str(r["opened_at"]), reverse=True)[:_RECENT]
    return {
        "all_time": _summ(rows),
        "last_30_days": _summ(since(30)),
        "last_7_days": _summ(since(7)),
        "equity_curve_r": _equity_curve(rows),
        "recent": [_public_trade(r) for r in recent],
    }


def _public_trade(row: dict[str, Any]) -> dict[str, Any]:
    pnl = _dec(row.get("pnl"))
    result = _dec(row.get("r_multiple"))
    outcome = "breakeven"
    if pnl is not None and pnl != 0:
        outcome = "win" if pnl > 0 else "loss"
    return {
        "opened_at": str(row["opened_at"]),
        "side": str(row.get("side") or "").upper(),
        "result_r": float(result) if result is not None else None,
        "outcome": outcome,
    }


def build_public_performance() -> dict[str, Any]:
    rows = fetch_closed_rows(since=None)
    if rows is None:
        return {"available": False}
    now = datetime.now(UTC)
    gold = [
        r
        for r in rows
        if is_gold_symbol(r.get("symbol")) and _when(r.get("opened_at")) is not None
    ]
    # Demo and real results are never mixed. A trade without a recorded account
    # type is never counted as real.
    real = [r for r in gold if r.get("account_mode") == "real"]
    demo = [r for r in gold if r.get("account_mode") != "real"]
    records = {"real": _record(real, now=now), "demo": _record(demo, now=now)}
    account = "real" if real else "demo"
    return {
        "available": True,
        "symbol": "XAUUSD",
        "account": account,
        "records": records,
        "generated_at": now.replace(microsecond=0).isoformat(),
        **records[account],
        "rules": _live_rules(),
        "verified_url": _verified_url(),
        "disclosure": (
            "All closed XAUUSD trades are included, wins and losses. "
            "Demo and real results are shown separately. "
            "Past results do not guarantee future results."
        ),
    }
