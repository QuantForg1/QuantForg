"""Small-account minimum lot (owner-approved alternative risk policy).

On a standard account of about $100, one minimum gold lot (0.01) can lose
8-15% of the account at the strategy's stop, so the normal 1% budget skips
every trade. With ``QF_SMALL_ACCOUNT_MIN_LOT`` on, the robot may take exactly
ONE minimum lot when that lot's full loss at the stop (spread, slippage and
commission included) stays within ``QF_SMALL_ACCOUNT_MAX_RISK_PCT`` of equity
(default 15, hard ceiling 20). Only when nothing else is open; never more than
the minimum lot. The daily stop for that entry rises to the same percentage,
so after one losing trade the day is over.
"""

from __future__ import annotations

import os
from decimal import Decimal, InvalidOperation

DEFAULT_MAX_RISK_PCT = Decimal("15")
HARD_CEILING_PCT = Decimal("20")


def _setting(name: str) -> str:
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = trend_setting(name)
    except Exception:
        raw = os.environ.get(name)
    return str(raw or "").strip()


def small_account_enabled() -> bool:
    return _setting("QF_SMALL_ACCOUNT_MIN_LOT").lower() in {"1", "true", "on", "yes"}


def small_account_max_risk_pct() -> Decimal:
    try:
        pct = Decimal(_setting("QF_SMALL_ACCOUNT_MAX_RISK_PCT") or DEFAULT_MAX_RISK_PCT)
    except InvalidOperation:
        pct = DEFAULT_MAX_RISK_PCT
    if pct <= 0:
        return Decimal("0")
    return min(pct, HARD_CEILING_PCT)


def min_lot_allowance_pct(volume: Decimal, min_lot: Decimal) -> Decimal | None:
    """Allowed % of equity for a minimum-lot entry, or None when not applicable."""
    if not small_account_enabled():
        return None
    if min_lot <= 0 or volume <= 0 or volume > min_lot:
        return None
    pct = small_account_max_risk_pct()
    return pct if pct > 0 else None
