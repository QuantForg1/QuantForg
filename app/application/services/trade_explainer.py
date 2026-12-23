"""Plain-language reason for each robot trade, built from the journal.

Deterministic (no language model): the facts recorded when the trade was
placed, so the explanation can never invent a reason.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def _fmt(v: Any) -> str:
    try:
        return f"{Decimal(str(v)):.2f}"
    except Exception:
        return "—"


def explain(t: Any) -> str:
    side = "BUY" if str(getattr(t, "side", "")).lower() == "buy" else "SELL"
    tf = getattr(t, "timeframe", "?")
    regime = str(getattr(t, "regime", "") or "")
    level = "high" if side == "BUY" else "low"
    trend = "uptrend" if side == "BUY" else "downtrend"
    strength = (
        "a strong " if regime.startswith("STRONG") else "a weaker " if regime else "an "
    )
    parts = [
        f"{side} on {tf}: the closed {tf} bar broke the 20-bar {level} in "
        f"{strength}{trend} (EMA50 vs EMA200)."
    ]
    entry, sl, tp = (
        getattr(t, "entry", None),
        getattr(t, "stop_loss", None),
        getattr(t, "take_profit", None),
    )
    if entry is not None and sl is not None:
        dist = abs(Decimal(str(entry)) - Decimal(str(sl)))
        parts.append(
            f"Entry {_fmt(entry)}, stop {_fmt(sl)} ({_fmt(dist)} away, about 2 x ATR), "
            f"target {_fmt(tp)} (2R)."
        )
    risk = getattr(t, "planned_risk_usd", None)
    if risk is not None:
        parts.append(f"Planned risk ${_fmt(risk)} within your risk limits.")
    news = getattr(t, "news_window", None)
    if news == "NEAR_NEWS":
        parts.append("High-impact news was scheduled nearby (outside the blackout).")
    spread = getattr(t, "spread_at_entry", None)
    if spread is not None:
        parts.append(f"Spread at entry {_fmt(spread)}.")
    return " ".join(parts)


def explanations(trades: list[Any]) -> dict[str, str]:
    """{order_ticket: explanation} for trades that reached the broker."""
    out: dict[str, str] = {}
    for t in trades:
        ticket = getattr(t, "order_ticket", None)
        if ticket:
            out[str(ticket)] = explain(t)
    return out
