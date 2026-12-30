"""Find the customer's own gold symbol on their broker.

Brokers name gold differently: XAUUSD, XAUUSDm, XAUUSDc (cent), XAUUSD.a,
XAUUSD#, XAUUSD+, XAUUSD_i, GOLD, GOLD.m ... The signal says "gold"; the
worker must trade the symbol this account can actually trade.
"""

from __future__ import annotations

from typing import Any

SYMBOL_TRADE_MODE_FULL = 4
_OTHER_CCY = ("EUR", "GBP", "AUD", "JPY", "CHF", "CAD", "CNH", "SGD", "TRY", "ZAR")


def is_usd_gold(name: str) -> bool:
    u = "".join(ch for ch in (name or "").upper() if ch.isalnum())
    if not u:
        return False
    if "XAUUSD" in u:
        return True
    if u.startswith("GOLD"):
        rest = u[4:]
        return not any(c in rest for c in _OTHER_CCY)
    return False


def _rank(sym: Any, requested: str, cent: bool) -> tuple[int, int, int, int, int]:
    name = str(getattr(sym, "name", "") or "")
    full = int(getattr(sym, "trade_mode", SYMBOL_TRADE_MODE_FULL) or 0)
    tradeable = 0 if full == SYMBOL_TRADE_MODE_FULL else 1
    exact = 0 if name.upper() == requested.upper() else 1
    looks_cent = name.lower().endswith("c") or ".c" in name.lower()
    cent_fit = 0 if looks_cent == cent else 1
    visible = 0 if getattr(sym, "visible", False) else 1
    return (tradeable, exact, cent_fit, visible, len(name))


def resolve_gold_symbol(mt5: Any, requested: str, *, cent: bool = False) -> str | None:
    """Best tradeable USD gold symbol for this account, or None."""
    req = (requested or "").strip()
    try:
        rows = mt5.symbols_get() or ()
    except Exception:
        rows = ()
    gold = [s for s in rows if is_usd_gold(str(getattr(s, "name", "") or ""))]
    if not gold:
        # Terminal returned no catalogue: try the requested name as is.
        return req if req and mt5.symbol_select(req, True) else None
    best = sorted(gold, key=lambda s: _rank(s, req, cent))[0]
    name = str(best.name)
    mt5.symbol_select(name, True)
    return name
