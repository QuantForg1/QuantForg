"""Stop management for open trend trades: pure price rules, no orders.

Two exit plans exist. A trade keeps the plan it was opened with:

* ``classic`` (default): breakeven, profit lock and optional H1 trail exactly
  as configured in the Admin Portal, with the 2R target.
* ``structure`` (owner switch, off by default): the target is 4R. From +1R the
  stop follows the last CONFIRMED swing of the signal timeframe, 0.25 x ATR
  behind it; at +2R it is at least at true breakeven.

Study: docs/production/TRADE_MANAGEMENT_2026_12_31.md. The stop only ever moves in the
trade's favour; callers must still confirm the broker accepted it.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from app.domain.institutional_trading.trend_following.engine import Bar, atr

CLASSIC = "classic"
STRUCTURE = "structure"

STRUCTURE_TARGET_R = Decimal("4")
STRUCTURE_START_R = Decimal("1")
STRUCTURE_BREAKEVEN_R = Decimal("2")
STRUCTURE_BUFFER_ATR = Decimal("0.25")
SWING_BARS = 3  # bars on each side that must be higher (low) / lower (high)
# Allowance for the stop filling a little past its price.
EXIT_SLIPPAGE = Decimal("0.10")
_D0 = Decimal("0")


def true_breakeven(
    *,
    side: str,
    entry: Decimal,
    volume: Decimal,
    money_per_unit_per_lot: Decimal,
    commission_usd: Decimal = _D0,
    swap_usd: Decimal = _D0,
    slippage: Decimal = EXIT_SLIPPAGE,
) -> Decimal:
    """Stop price at which closing costs nothing: commission, swap, slippage.

    ``entry`` is the fill price (ask for a buy, bid for a sell) and a stop
    fills on the opposite side at the stop price, so the spread is already in
    the entry. Only a swap that was charged (negative) adds to the cost.
    """
    cost = slippage
    per_unit = volume * money_per_unit_per_lot
    if per_unit > 0:
        cost += (abs(commission_usd) + max(-swap_usd, _D0)) / per_unit
    return entry + cost if side == "buy" else entry - cost


def confirmed_swing(bars: Sequence[Bar], side: str) -> float | None:
    """Last swing low (buy) or high (sell) with SWING_BARS closed bars after it.

    ``bars`` must all be closed. The newest bars cannot be a swing yet, so an
    unconfirmed turn is never used.
    """
    n = SWING_BARS
    for i in range(len(bars) - 1 - n, n - 1, -1):
        window = bars[i - n : i + n + 1]
        if side == "buy" and bars[i].low == min(b.low for b in window):
            return bars[i].low
        if side != "buy" and bars[i].high == max(b.high for b in window):
            return bars[i].high
    return None


def structure_stop(
    bars: Sequence[Bar], side: str, *, spread: Decimal
) -> tuple[Decimal, Decimal, Decimal] | None:
    """(stop, swing, atr) behind the last confirmed swing, or None."""
    swing = confirmed_swing(bars, side)
    values = atr(bars)
    if swing is None or not values or values[-1] <= 0:
        return None
    a, level = Decimal(str(values[-1])), Decimal(str(swing))
    gap = STRUCTURE_BUFFER_ATR * a
    # Bars are bid prices; a sell stop fills on the ask.
    stop = level - gap if side == "buy" else level + gap + spread
    return stop, level, a


def tighter(side: str, new: Decimal, current: Decimal) -> bool:
    """True when ``new`` is a real improvement on the broker's current stop."""
    if new <= 0:
        return False
    if current <= 0:
        return True
    return new > current if side == "buy" else new < current


def broker_accepts(
    side: str, stop: Decimal, *, bid: Decimal, ask: Decimal, min_distance: Decimal
) -> bool:
    """Right side of the price and outside the broker's stop/freeze distance."""
    if side == "buy":
        return stop < bid and bid - stop >= min_distance
    return stop > ask and stop - ask >= min_distance
