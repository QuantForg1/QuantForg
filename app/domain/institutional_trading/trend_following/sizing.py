"""Risk-based lot sizing for the trend strategy (never rounds risk upwards)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

# Leave room under the OMS planned-risk cap for rounding and price drift.
BUDGET_HEADROOM = Decimal("0.97")


@dataclass(frozen=True, slots=True)
class LotPlan:
    lots: Decimal
    planned_risk_usd: Decimal
    reason: str = ""

    @property
    def ok(self) -> bool:
        return self.lots > 0 and not self.reason


def size_lots(
    *,
    budget_usd: Decimal,
    stop_distance: Decimal,
    spread: Decimal,
    slippage: Decimal,
    money_per_unit_per_lot: Decimal,
    commission_per_order: Decimal,
    min_lot: Decimal,
    lot_step: Decimal,
    max_lot: Decimal,
) -> LotPlan:
    """Largest lot whose loss at the stop (costs included) fits ``budget_usd``.

    Loss per lot = (stop + spread + slippage) x money per price unit per lot.
    A broker minimum lot above the budget is a skip, never a forced trade.
    """
    zero = Decimal("0")
    if budget_usd <= 0:
        return LotPlan(zero, zero, "RISK_BUDGET_ZERO")
    if stop_distance <= 0 or money_per_unit_per_lot <= 0:
        return LotPlan(zero, zero, "INVALID_STOP_OR_CONTRACT")
    if min_lot <= 0 or lot_step <= 0 or max_lot < min_lot:
        return LotPlan(zero, zero, "INVALID_BROKER_LOT_SPEC")
    fee = max(commission_per_order, zero)
    usable = budget_usd * BUDGET_HEADROOM - fee
    per_lot = (stop_distance + max(spread, zero) + max(slippage, zero)) * (
        money_per_unit_per_lot
    )
    if usable <= 0:
        return LotPlan(zero, zero, "MIN_LOT_ABOVE_RISK_BUDGET")
    steps = (usable / per_lot / lot_step).to_integral_value(rounding=ROUND_DOWN)
    lots = (steps * lot_step).quantize(lot_step)
    cap_steps = (max_lot / lot_step).to_integral_value(rounding=ROUND_DOWN)
    lots = min(lots, (cap_steps * lot_step).quantize(lot_step))
    if lots < min_lot:
        need = (min_lot * per_lot + fee).quantize(Decimal("0.01"))
        return LotPlan(zero, need, "MIN_LOT_ABOVE_RISK_BUDGET")
    planned = (lots * per_lot + fee).quantize(Decimal("0.01"))
    return LotPlan(lots, planned)
