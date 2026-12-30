"""Risk-based lot size for a customer's MT5 account (normal and cent accounts).

Money is always counted in the ACCOUNT currency, using the broker's own
``tick_value / tick_size`` for one lot. On a cent account (balance in US
cents) that is the only correct unit: using the contract size there would
understate the loss a hundred times. A cent account without tick data is
refused, never guessed.

A broker minimum lot that would risk more than the budget is a skip, never a
forced trade. Nothing here sends orders.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal, InvalidOperation
from typing import Any

# Leave room under the planned-risk check for rounding and price drift.
BUDGET_HEADROOM = Decimal("0.97")
SLIPPAGE = Decimal("0.10")
STANDARD_OZ_PER_LOT = Decimal("100")
_CENT_CODES = {"USC", "EUC", "GBC", "USX", "USCENT"}


def _dec(value: object) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return out if out.is_finite() else None


def is_cent_currency(code: object) -> bool:
    raw = "".join(ch for ch in str(code or "").upper() if ch.isalpha())
    return raw in _CENT_CODES or "CENT" in raw


def money_per_price_unit(snapshot: dict[str, Any]) -> tuple[Decimal | None, str]:
    """Account-currency value of a 1.00 price move for one lot, and a reason."""
    tick_value = _dec(snapshot.get("tick_value"))
    tick_size = _dec(snapshot.get("tick_size"))
    if tick_value and tick_size and tick_value > 0 and tick_size > 0:
        return tick_value / tick_size, ""
    if is_cent_currency(snapshot.get("currency")):
        return None, "CENT_ACCOUNT_TICK_VALUE_MISSING"
    contract = _dec(snapshot.get("contract_size"))
    if contract and contract > 0:
        return contract, ""
    return None, "CONTRACT_UNKNOWN"


@dataclass(frozen=True, slots=True)
class SizeResult:
    lots: Decimal
    planned_loss: Decimal
    reason: str = ""

    @property
    def ok(self) -> bool:
        return self.lots > 0 and not self.reason


def size_for_account(
    *,
    snapshot: dict[str, Any],
    risk_pct: Decimal,
    entry: Decimal,
    stop_loss: Decimal,
    commission_per_lot: Decimal = Decimal("0"),
    max_standard_lots: Decimal | None = None,
) -> SizeResult:
    """Largest lot whose loss at the stop (costs included) fits risk_pct of equity.

    ``max_standard_lots`` caps exposure in standard gold lots (100 oz in the
    account's money), so the same cap means the same exposure on a cent account.
    """
    zero = Decimal("0")
    equity = _dec(snapshot.get("equity"))
    bid, ask = _dec(snapshot.get("bid")), _dec(snapshot.get("ask"))
    if not equity or equity <= 0:
        return SizeResult(zero, zero, "EQUITY_UNKNOWN")
    if risk_pct <= 0:
        return SizeResult(zero, zero, "RISK_BUDGET_ZERO")
    money, why = money_per_price_unit(snapshot)
    if money is None:
        return SizeResult(zero, zero, why)
    stop = abs(entry - stop_loss)
    if stop <= 0:
        return SizeResult(zero, zero, "INVALID_STOP")
    spread = (ask - bid) if (bid and ask and ask >= bid) else zero
    vmin = _dec(snapshot.get("volume_min")) or Decimal("0.01")
    step = _dec(snapshot.get("volume_step")) or Decimal("0.01")
    vmax = _dec(snapshot.get("volume_max")) or Decimal("100")
    if vmin <= 0 or step <= 0 or vmax < vmin:
        return SizeResult(zero, zero, "INVALID_BROKER_LOT_SPEC")
    cent = is_cent_currency(snapshot.get("currency"))
    fee_per_lot = max(commission_per_lot, zero) * (Decimal("100") if cent else 1)
    per_lot = (stop + spread + SLIPPAGE) * money + fee_per_lot
    budget = equity * risk_pct / Decimal("100") * BUDGET_HEADROOM
    steps = (budget / per_lot / step).to_integral_value(rounding=ROUND_DOWN)
    lots = steps * step
    cap = vmax
    if max_standard_lots is not None and max_standard_lots > 0:
        # Standard lot = 100 oz; in account money one price unit is worth
        # 100 (x100 again on a cent account).
        std_money = STANDARD_OZ_PER_LOT * (Decimal("100") if cent else 1)
        cap = min(cap, max_standard_lots * std_money / money)
    cap = (cap / step).to_integral_value(rounding=ROUND_DOWN) * step
    lots = min(lots, cap)
    if lots < vmin:
        need = (vmin * per_lot).quantize(Decimal("0.01"))
        from app.domain.multi_account.small_account import min_lot_allowance_pct

        allow = min_lot_allowance_pct(vmin, vmin)
        if (
            allow is not None
            and not snapshot.get("open_positions")
            and vmin <= cap
            and need <= equity * allow / Decimal("100")
        ):
            return SizeResult(vmin.quantize(step), need)
        return SizeResult(zero, need, "MIN_LOT_ABOVE_RISK_BUDGET")
    lots = lots.quantize(step)
    return SizeResult(lots, (lots * per_lot).quantize(Decimal("0.01")))
