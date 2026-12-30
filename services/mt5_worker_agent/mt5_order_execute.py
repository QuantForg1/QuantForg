"""Local MT5 market order_send for multi-account OMS (Windows worker only).

Requires an already-authenticated portable terminal session.
Never logs passwords. Never uses Program Files LIVE terminal.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

logger = logging.getLogger(__name__)


def _filling_modes(info: Any) -> list[int]:
    """Filling modes the symbol allows (IOC=1, FOK=0, RETURN=2), best first.

    Bit flags from symbol_info.filling_mode: 1 = FOK, 2 = IOC. With none set,
    market/exchange execution needs RETURN. A full fallback chain follows so a
    10030 "unsupported filling" reply moves on to the next mode.
    """
    flags = int(getattr(info, "filling_mode", 0) or 0)
    ordered: list[int] = []
    if flags & 2:
        ordered.append(1)
    if flags & 1:
        ordered.append(0)
    if not ordered:
        ordered.append(2)
    for mode in (1, 0, 2):
        if mode not in ordered:
            ordered.append(mode)
    return ordered


def execute_market_order(
    *,
    symbol: str,
    side: str,
    volume: str | float | Decimal,
    stop_loss: str | float | Decimal | None,
    take_profit: str | float | Decimal | None = None,
    deviation: int = 20,
    magic: int = 120212,
    comment: str = "qf-ma-oms",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Place a market order on the current MT5 session.

    Returns a sanitized result dict (no secrets).
    """
    sym = str(symbol or "").strip()
    sd = str(side or "").strip().upper()
    if not sym or sd not in {"BUY", "SELL"}:
        return {"ok": False, "error": "invalid_symbol_or_side", "order_send": False}
    if stop_loss is None or str(stop_loss).strip() == "":
        return {
            "ok": False,
            "error": "mandatory_stop_loss_missing",
            "order_send": False,
        }
    try:
        vol = float(Decimal(str(volume)))
        sl = float(Decimal(str(stop_loss)))
        tp = float(Decimal(str(take_profit))) if take_profit not in (None, "") else 0.0
    except Exception:
        return {"ok": False, "error": "invalid_numeric_fields", "order_send": False}
    if vol <= 0:
        return {"ok": False, "error": "volume_non_positive", "order_send": False}

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "order_send": False,
            "symbol": sym,
            "side": sd,
            "volume": str(vol),
            "stop_loss": str(sl),
            "take_profit": str(tp) if tp else None,
            "retcode": None,
            "order_ticket": None,
            "deal_ticket": None,
            "comment": "dry_run_no_broker_submit",
        }

    try:
        import MetaTrader5 as mt5  # type: ignore
    except Exception as exc:
        return {
            "ok": False,
            "error": "mt5_package_unavailable",
            "detail": type(exc).__name__,
            "order_send": False,
        }

    from services.mt5_worker_agent.gold_symbol import resolve_gold_symbol

    account = mt5.account_info()
    currency = str(getattr(account, "currency", "") or "").upper()
    resolved = resolve_gold_symbol(
        mt5, sym, cent=("USC" in currency or "CENT" in currency)
    )
    if resolved is None:
        return {
            "ok": False,
            "error": "symbol_select_failed",
            "symbol": sym,
            "order_send": False,
        }
    sym = resolved

    info = mt5.symbol_info(sym)
    tick = mt5.symbol_info_tick(sym)
    if info is None or tick is None:
        return {"ok": False, "error": "symbol_quote_unavailable", "symbol": sym}

    # Volume on the broker's grid: round DOWN to the step, never above max.
    vmin = float(getattr(info, "volume_min", 0.01) or 0.01)
    vstep = float(getattr(info, "volume_step", 0.01) or 0.01)
    vmax = float(getattr(info, "volume_max", 100.0) or 100.0)
    steps = int((min(vol, vmax) + 1e-9) / vstep)
    vol = round(steps * vstep, 8)
    if vol < vmin - 1e-9:
        return {
            "ok": False,
            "error": "volume_below_broker_minimum",
            "symbol": sym,
            "volume_min": str(vmin),
            "order_send": False,
        }

    order_type = mt5.ORDER_TYPE_BUY if sd == "BUY" else mt5.ORDER_TYPE_SELL
    digits = int(getattr(info, "digits", 2) or 2)
    point = float(getattr(info, "point", 0.0) or 0.0) or 10.0**-digits
    stops_level = int(getattr(info, "trade_stops_level", 0) or 0) * point
    sl = round(sl, digits)
    tp = round(tp, digits) if tp else 0.0

    def _check(price: float) -> str | None:
        # Never move the stop for the customer: if the market already passed
        # it (or the target), the setup is gone and nothing is sent.
        if (sd == "BUY" and sl >= price) or (sd == "SELL" and sl <= price):
            return "stop_already_passed"
        if tp and ((sd == "BUY" and tp <= price) or (sd == "SELL" and tp >= price)):
            return "target_already_passed"
        if stops_level and abs(price - sl) < stops_level:
            return "stop_too_close_for_broker"
        return None

    price = float(tick.ask if sd == "BUY" else tick.bid)
    problem = _check(price)
    if problem:
        return {
            "ok": False,
            "error": problem,
            "symbol": sym,
            "price": str(price),
            "stop_loss": str(sl),
            "order_send": False,
        }
    sl_adjusted = False
    request: dict[str, Any] = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": sym,
        "volume": vol,
        "type": order_type,
        "price": price,
        "sl": sl,
        "tp": tp,
        "deviation": int(deviation),
        "magic": int(magic),
        "comment": str(comment)[:31],
        "type_time": mt5.ORDER_TIME_GTC,
    }
    modes = _filling_modes(info)
    result = None
    for attempt in range(len(modes) + 2):
        request["type_filling"] = modes[min(attempt, len(modes) - 1)]
        result = mt5.order_send(request)
        code = int(getattr(result, "retcode", -1)) if result is not None else -1
        if code in (10013, 10030) and attempt + 1 < len(modes):
            continue  # filling mode not accepted: next allowed mode
        if code in (10004, 10020, 10021) and attempt < 2:
            # Requote / price moved: one fresh price, same stop rules.
            fresh = mt5.symbol_info_tick(sym)
            if fresh is None:
                break
            request["price"] = float(fresh.ask if sd == "BUY" else fresh.bid)
            if _check(request["price"]):
                break
            continue
        break
    price = float(request["price"])
    if result is None:
        err = mt5.last_error()
        return {
            "ok": False,
            "error": "order_send_null",
            "mt5_last_error": str(err),
            "order_send": True,
            "symbol": sym,
            "side": sd,
            "volume": str(vol),
            "price": str(price),
        }

    retcode = int(getattr(result, "retcode", -1))
    ok = retcode in (10009, 10010)  # DONE, or DONE_PARTIAL (filled in part)
    return {
        "ok": ok,
        "order_send": True,
        "retcode": retcode,
        "order_ticket": int(getattr(result, "order", 0) or 0) or None,
        "deal_ticket": int(getattr(result, "deal", 0) or 0) or None,
        "symbol": sym,
        "side": sd,
        "volume": str(vol),
        "price": str(getattr(result, "price", price)),
        "comment": str(getattr(result, "comment", "") or "")[:200],
        "request_price": str(price),
        "stop_loss": str(sl),
        "take_profit": str(tp) if tp else None,
        "sl_adjusted_for_market": sl_adjusted,
    }
