"""Customer-safe robot status: online/paused, plain reason, last activity.

No broker names, account numbers, balances or positions are exposed.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.application.services.edge_ledger import _when, fetch_closed_rows


def _market_open(now: datetime) -> bool:
    """XAUUSD trades Mon-Fri; closed from Fri 21:00 UTC to Sun 22:00 UTC."""
    wd, h = now.weekday(), now.hour
    if wd == 5:
        return False
    if wd == 4 and h >= 21:
        return False
    return not (wd == 6 and h < 22)


def classify(
    state: str, *, now: datetime, last_trade: datetime | None
) -> tuple[str, str]:
    """(status, plain-language reason) from the runtime state."""
    if not _market_open(now):
        return "market_closed", "The gold market is closed for the weekend."
    st = (state or "").upper()
    if st == "ENABLED":
        if last_trade is None:
            return "active", "Active and scanning for a valid setup."
        return "active", "Active. The robot only trades when every rule passes."
    if st in {"PAUSED", "DISABLED", "ARMED", ""}:
        return (
            "paused",
            "Trading is paused. No new trades will open until it is resumed.",
        )
    return "unknown", "Status is being refreshed."


def build_robot_health() -> dict[str, Any]:
    now = datetime.now(UTC)
    state = ""
    try:
        from app.application.services.ops_state_persistence import load_ops_state

        state = str(load_ops_state().get("live_trading_runtime_state") or "")
    except Exception:
        state = ""
    rows = fetch_closed_rows(since=None) or []
    times = [t for r in rows if (t := _when(r.get("opened_at"))) is not None]
    last_trade = max(times) if times else None
    status, reason = classify(state, now=now, last_trade=last_trade)
    today = [t for t in times if t.date() == now.date()]
    return {
        "status": status,
        "reason": reason,
        "symbol": "XAUUSD",
        "market_open": _market_open(now),
        "last_trade_at": (
            last_trade.replace(microsecond=0).isoformat() if last_trade else None
        ),
        "trades_today": len(today),
        "as_of": now.replace(microsecond=0).isoformat(),
    }
