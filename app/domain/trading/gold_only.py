"""Trading symbol policy — gold-only autonomous universe.

``GOLD_ONLY_MODE`` is the single source of truth for autonomous execution.
Alpha, multi-symbol, and multi-asset scan flags must not silently expand the
universe when gold-only is enabled.

Logical desk remains ``XAUUSD``. Catalogue/MT5 operations use the broker
spelling the live symbol list actually contains. This module never invents
a suffix such as ``XAUUSD_i``.
"""

from __future__ import annotations

from typing import Any

GOLD_SYMBOL = "XAUUSD"
CANONICAL_GOLD_BROKER_DISPLAY = "XAUUSD_i"
AUTONOMOUS_DISPLAY_NAME = "XAUUSD (Gold)"
DISABLED_AUTONOMOUS_SYMBOL = "DISABLED_AUTONOMOUS_SYMBOL"
_BARE_GOLD_CODES = frozenset({"XAUUSD", "GOLD", "XAUUSDM"})


class DisabledAutonomousSymbolError(ValueError):
    """Auditable reject — never converts another desk into XAUUSD_i."""

    code = DISABLED_AUTONOMOUS_SYMBOL

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        super().__init__(
            f"{DISABLED_AUTONOMOUS_SYMBOL}: QuantForg trades XAUUSD only — "
            f"rejected symbol {symbol!r}"
        )


def gold_only_enabled() -> bool:
    """Authoritative autonomous gold-only switch.

    BROKER_DISCOVERED and FAIL_CLOSED disable the gold clamp. GOLD_ONLY still
    reads ``settings.gold_only_mode``. Institutional Alpha / multi-symbol flags
    do not lift GOLD_ONLY.
    """
    try:
        from app.domain.trading.execution_universe import (
            MODE_BROKER_DISCOVERED,
            MODE_FAIL_CLOSED,
            execution_universe_mode,
        )

        mode = execution_universe_mode()
        if mode in {MODE_BROKER_DISCOVERED, MODE_FAIL_CLOSED}:
            return False
    except Exception:  # noqa: S110  # settings import is best-effort
        pass
    try:
        from core.config.settings import get_settings

        settings = get_settings()
        return bool(getattr(settings, "gold_only_mode", True))
    except Exception:
        return True


def default_trading_symbol() -> str:
    try:
        from core.config.settings import get_settings

        settings = get_settings()
        if not gold_only_enabled():
            return str(
                getattr(settings, "default_trading_symbol", GOLD_SYMBOL) or GOLD_SYMBOL
            )
    except Exception:  # noqa: S110  # best-effort optional path
        pass
    return GOLD_SYMBOL


def is_bare_gold_symbol(code: str) -> bool:
    """True for unsuffixed gold aliases (XAUUSD, GOLD, XAUUSDM).

    A bare code is not a broker rejection. The live catalogue decides whether
    that spelling is tradable.
    """
    u = (code or "").strip().upper()
    if not u:
        return False
    if u in _BARE_GOLD_CODES:
        return True
    compact = "".join(ch for ch in u if ch.isalnum())
    return compact in {"XAUUSD", "GOLD", "XAUUSDM"}


def canonical_gold_execution_symbol(preferred: str | None = None) -> str:
    """Strategy gold symbol. A real suffix is kept. A bare code stays XAUUSD.

    The broker spelling comes from the live catalogue. This helper does not
    invent ``XAUUSD_i`` when the caller passed unsuffixed gold.
    """
    pref = (preferred or "").strip()
    if pref and is_gold_symbol(pref):
        return display_autonomous_symbol(pref)
    return GOLD_SYMBOL


_NON_USD_QUOTES = ("EUR", "GBP", "AUD", "JPY", "CHF", "CAD", "CNH", "SGD", "TRY", "ZAR")


def is_gold_symbol(code: str) -> bool:
    u = "".join(ch for ch in (code or "").strip().upper() if ch.isalnum() or ch == ".")
    if not u:
        return False
    if u in {GOLD_SYMBOL, "GOLD", "XAUUSDM"}:
        return True
    if "XAUUSD" in u or ("XAU" in u and "USD" in u):
        return True
    # Brokers that call USD gold "GOLD" with a suffix: GOLD.m, GOLDm#, GOLD+ ...
    if u.startswith("GOLD"):
        rest = "".join(ch for ch in u[4:] if ch.isalnum())
        return len(rest) <= 3 and not any(q in rest for q in _NON_USD_QUOTES)
    return False


def pick_gold_broker_symbol(rows: Any) -> str:
    """Best tradeable USD gold code from a broker catalogue, or "".

    Used when the catalogue has no XAUUSD-style code (for example XM's GOLD).
    Prefers full trade mode, then XAUUSD spellings, then the shortest name.
    """
    best: tuple[tuple[int, int, int], str] | None = None
    for row in rows or ():
        if isinstance(row, dict):
            code = str(row.get("code") or row.get("name") or "").strip()
            mode = row.get("trade_mode")
        else:
            code = str(getattr(row, "code", "") or getattr(row, "name", "") or "")
            mode = getattr(row, "trade_mode", None)
        if not code or not is_gold_symbol(code):
            continue
        try:
            full = 0 if mode is None or int(mode) == 4 else 1
        except (TypeError, ValueError):
            full = 1
        xau = 0 if "XAU" in code.upper() else 1
        key = (full, xau, len(code))
        if best is None or key < best[0]:
            best = (key, code)
    return best[1] if best else ""


def display_autonomous_symbol(code: str | None = None) -> str:
    """Keep the caller's gold spelling. Only ``_I`` is normalized to ``_i``.

    Unsuffixed ``XAUUSD`` stays ``XAUUSD``. A suffix is not invented.
    """
    raw = (code or "").strip()
    if not raw:
        return GOLD_SYMBOL
    compact = "".join(ch for ch in raw.upper() if ch.isalnum())
    if compact in {"GOLD", "XAUUSDM"}:
        return GOLD_SYMBOL
    u = raw.upper()
    if u.endswith("_I") and len(u) > 2:
        return f"{u[:-2]}_i"
    return raw


def autonomous_execution_symbols(
    *,
    broker_symbol_rows: tuple[dict[str, Any], ...] | list[dict[str, Any]] | None = None,
    mt5_adapter: Any | None = None,
) -> tuple[str, ...]:
    """Authoritative autonomous execution universe.

    Gold-only uses the catalogue spelling when rows are supplied. Unsuffixed
    ``XAUUSD`` is returned when that is the catalogue code or when no
    catalogue was supplied. A suffix is used only when the catalogue lists it
    and does not list the bare strategy symbol.

    BROKER_DISCOVERED: exact LIVE_BROKER codes from existing MT5Adapter.symbols.
    Missing/mock/injected catalogues fail closed (empty). Never falls back to
    a hardcoded FX list or an invented ``XAUUSD_i``.
    """
    from app.domain.trading.execution_universe import (
        MODE_BROKER_DISCOVERED,
        MODE_FAIL_CLOSED,
        execution_universe_mode,
        live_execution_symbols,
    )

    mode = execution_universe_mode()
    if mode == MODE_FAIL_CLOSED:
        return ()
    if mode == MODE_BROKER_DISCOVERED:
        return live_execution_symbols(mt5_adapter=mt5_adapter)
    if not gold_only_enabled():
        return ()
    resolved = ""
    try:
        from app.domain.institutional_trading.ai_scalping.universe_discovery import (
            resolve_canonical_market_data_symbol,
        )

        resolved = resolve_canonical_market_data_symbol(
            GOLD_SYMBOL, broker_symbol_rows=broker_symbol_rows
        )
    except Exception:
        resolved = ""
    if resolved and is_gold_symbol(resolved):
        return (resolved,)
    if broker_symbol_rows:
        return ()
    return (GOLD_SYMBOL,)


def is_autonomous_execution_symbol(code: str | None) -> bool:
    raw = (code or "").strip()
    if not raw:
        return False
    if gold_only_enabled():
        return is_gold_symbol(raw)
    try:
        from app.domain.trading.execution_universe import execution_symbol_allowed

        return execution_symbol_allowed(raw)
    except Exception:
        return False


def filter_autonomous_symbols(codes: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in codes:
        code = str(raw or "").strip().upper()
        if not code or code in seen:
            continue
        if not is_autonomous_execution_symbol(code):
            continue
        seen.add(code)
        out.append(code)
    return tuple(out)


def same_gold_identity(left: str | None, right: str | None) -> bool:
    """True when both codes are the same desk, including XAUUSD vs XAUUSD_i."""
    a = str(left or "").strip().upper()
    b = str(right or "").strip().upper()
    if not a or not b:
        return False
    if a == b:
        return True
    return is_gold_symbol(a) and is_gold_symbol(b)


def symbol_in_scan_universe(
    symbol: str | None,
    universe: tuple[str, ...] | list[str] | set[str] | None,
) -> bool:
    """Membership with gold-identity — XAUUSD_i is not dropped vs XAUUSD."""
    code = str(symbol or "").strip().upper()
    if not code:
        return False
    pool = {
        str(item or "").strip().upper()
        for item in (universe or ())
        if str(item or "").strip()
    }
    if not pool:
        return True
    if code in pool:
        return True
    return is_gold_symbol(code) and any(is_gold_symbol(item) for item in pool)


def gold_only_diagnostics(
    *,
    broker_symbol_rows: tuple[dict[str, Any], ...] | list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Operator/API visibility. Backend remains authoritative."""
    enabled = gold_only_enabled()
    universe = list(autonomous_execution_symbols(broker_symbol_rows=broker_symbol_rows))
    if enabled:
        display = [display_autonomous_symbol(s) for s in universe] or [GOLD_SYMBOL]
        canonical = display[0]
    else:
        display = universe
        canonical = universe[0] if universe else GOLD_SYMBOL
    from app.domain.trading.xauusd_specs import MAX_LEVERAGE

    desk_max = str(MAX_LEVERAGE)
    from app.domain.trading.execution_universe import execution_universe_diagnostics

    obs = execution_universe_diagnostics()
    return {
        "gold_only_mode": enabled,
        "execution_universe_mode": obs.get("execution_universe_mode"),
        "catalogue_source": obs.get("catalogue_source"),
        "catalogue_symbol_count": obs.get("catalogue_symbol_count"),
        "execution_candidate_count": obs.get("execution_candidate_count"),
        "execution_rejected_count": obs.get("execution_rejected_count"),
        "execution_unavailable_reason": obs.get("execution_unavailable_reason"),
        "execution_universe": display,
        "execution_universe_gateway": universe,
        "logical_symbol": GOLD_SYMBOL,
        "canonical_symbol": canonical,
        "display_name": AUTONOMOUS_DISPLAY_NAME,
        "other_pairs_autonomous": "DISABLED" if enabled else "ENABLED",
        "trading_mode": "GOLD_ONLY" if enabled else "MULTI_SYMBOL",
        "rotate_focus_allowed": not enabled,
        "desk_max_leverage": desk_max,
        "disabled_autonomous_code": DISABLED_AUTONOMOUS_SYMBOL,
    }


def resolve_trading_symbol(code: str | None = None) -> str:
    """Resolve symbol — gold-only mandate when enabled; else pass-through.

    Preserves catalogue broker form (``XAUUSD_I``) when provided. Does not
    strip gold to bare ``XAUUSD``.
    """
    raw = (code or "").strip().upper()
    if gold_only_enabled():
        if not raw:
            return canonical_gold_execution_symbol().upper()
        if is_gold_symbol(raw) and not is_bare_gold_symbol(raw):
            return raw
        if is_gold_symbol(raw):
            return canonical_gold_execution_symbol(raw).upper()
        # Never silently convert EURUSD/etc into XAUUSD_i (read-only pass-through).
        return raw
    return raw or default_trading_symbol() or GOLD_SYMBOL


def filter_gold_symbols(codes: list[str]) -> list[str]:
    return [c for c in codes if is_gold_symbol(c)]


def require_xauusd(symbol: str) -> str:
    """Normalize and reject non-gold symbols when gold-only is active.

    Keeps the incoming gold broker form. Never rewrites ``XAUUSD_I`` to
    bare ``XAUUSD``.
    """
    raw = (symbol or "").strip().upper()
    if gold_only_enabled() and not is_gold_symbol(raw):
        raise DisabledAutonomousSymbolError(symbol)
    if gold_only_enabled():
        if raw and is_gold_symbol(raw) and not is_bare_gold_symbol(raw):
            return raw
        return canonical_gold_execution_symbol(raw).upper()
    return resolve_trading_symbol(symbol)


def require_gold_trading_symbol(symbol: str | None) -> str:
    """Hard Gold gate for analysis, signals, and order intents.

    Always rejects non-Gold desks (EURUSD, crypto, indices, etc.), even when
    catalogue discovery exposes other symbols for unrelated gateway functions.
    Preserves broker-suffixed Gold forms (``XAUUSD_i``, ``XAUUSD.a``).
    """
    raw = (symbol or "").strip().upper()
    if not raw or not is_gold_symbol(raw):
        raise DisabledAutonomousSymbolError(symbol or "")
    if is_bare_gold_symbol(raw):
        return canonical_gold_execution_symbol(raw).upper()
    return raw


def map_broker_gold_symbol(broker_code: str | None) -> str | None:
    """Map broker Gold aliases to canonical desk identity, or None if not Gold."""
    raw = (broker_code or "").strip()
    if not raw or not is_gold_symbol(raw):
        return None
    try:
        return require_gold_trading_symbol(raw)
    except DisabledAutonomousSymbolError:
        return None
