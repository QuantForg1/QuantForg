"""Live executor for the QuantForg 2.0 trend strategy.

Enabled with ``QF_LIVE_STRATEGY=trend``. Every cycle it:

1. installs the account owner's effective risk policy (worker ack included),
2. records the equity peak and applies the drawdown throttle,
3. reconciles closed trend positions into the journal (P/L and R),
4. checks Strategy Health (PAUSE stops new entries),
5. reads closed M15/H1 bars and evaluates the trend rules on the last closed
   bar of the timeframe the account can afford (H1 when 1 x min lot fits the
   per-trade budget at H1 stops, else M15),
6. sizes from the risk budget (never forcing the broker minimum lot),
7. claims the signal in the journal, then submits through the guarded OMS
   port. The OMS keeps every existing guard: live-trading switch, kill switch,
   account binding, gold-only, owner planned-risk and daily-loss limits.

Nothing here changes stops after entry: the broker holds SL and TP.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import time
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.application.services.trend_settings_store import trend_setting
from app.application.services.trend_trade_store import (
    STATUS_CLOSED,
    STATUS_OPEN,
    STATUS_PENDING,
    STATUS_REJECTED,
    TrendTrade,
    TrendTradeStore,
    closed_rows,
    get_trend_trade_store,
)
from app.domain.institutional_trading.trend_following.engine import (
    ATR_PERIOD,
    H1_BARS_FOR_H4,
    MIN_BARS,
    SLIPPAGE,
    STOP_ATR,
    TARGET_R,
    Bar,
    atr,
    confirmations_ok,
    latest_signal,
    m15_quality_ok,
    strong_trend,
    timeframe_for_equity,
)
from app.domain.institutional_trading.trend_following.health import (
    COOLDOWN_DAYS,
    equity_curve_scale,
    health_lifecycle,
    health_report,
    loss_streak_cooldown_until,
    strategy_health,
)
from app.domain.institutional_trading.trend_following.sizing import size_lots
from core.logging import get_logger

logger = get_logger(__name__)

TREND_COMMENT_PREFIX = "QF-TREND"
BARS_TO_LOAD = 260
DEFAULT_INTERVAL_SECONDS = 30.0
# Skip a breakout that already ran this far past the signal close (x stop).
MAX_CHASE_STOP_FRACTION = Decimal("0.5")
# Breakeven (2026-12-18 study): at +1R the H1 stop moves to entry + spread.
# Same R per trade, lower drawdown on H1. On M15 it halved R per trade, so
# M15 keeps the original stop and uses the tested 24h time stop instead.
BREAKEVEN_TRIGGER_R: dict[str, Decimal | None] = {
    "H1": Decimal("1"),
    "M15": None,
    "M5": None,
}
BREAKEVEN_BUFFER = Decimal("0.05")
TIME_STOP_HOURS: dict[str, int | None] = {"M5": 24, "M15": 24, "H1": None}
_D0 = Decimal("0")


_TF_ORDER = ("H1", "M15", "M5")
# 2026-12-22 study (H1, strength filter, BE at 1R, 2R target): stop 2.0 x ATR
# PF 1.73 / 136R, 1.5 x PF 1.54 / 127R, 1.0 x PF 1.38 / 107R; all positive.
# Smaller multiples let H1 trade from ~$2,700 and ~$1,800 at 1% risk.
H1_ADAPTIVE_STOP_MULTIPLES = (Decimal("2.0"), Decimal("1.5"), Decimal("1.0"))


def extra_timeframes() -> set[str]:
    """Optional extra signal timeframes (off by default).

    ``QF_TREND_EXTRA_TIMEFRAMES`` e.g. ``M15``, ``H1,M15`` or ``M5``. The
    primary timeframe (H1 if the account can afford it, else M15) is always
    on; extras add entries under the same position cap and risk budget.
    Studies: H1 + M15 together +6% total R with higher drawdown; M5 positive
    only with strict filters on 7 weeks of data.
    """
    raw = (trend_setting("QF_TREND_EXTRA_TIMEFRAMES") or "").upper()
    return {tf for tf in (p.strip() for p in raw.split(",")) if tf in _TF_ORDER}


def _setting_decimal(name: str, default: str, lo: str, hi: str) -> Decimal | None:
    raw = (trend_setting(name) or default).strip().lower()
    if raw in {"", "off", "none", "0"}:
        return None
    try:
        value = Decimal(raw)
    except Exception:
        return Decimal(default) if default not in {"", "off"} else None
    return value if Decimal(lo) <= value <= Decimal(hi) else None


def breakeven_trigger_r(timeframe: str) -> Decimal | None:
    """+R at which the stop moves to entry + spread.

    H1 always at +1R (tested). M15/M5 follow ``QF_TREND_BREAKEVEN_R``
    (default 1, owner decision 30 Dec 2026; "off" restores the tested M15
    behaviour of keeping the original stop).
    """
    fixed = BREAKEVEN_TRIGGER_R.get(timeframe)
    if fixed is not None:
        return fixed
    return _setting_decimal("QF_TREND_BREAKEVEN_R", "1", "0.3", "3")


def profit_lock() -> tuple[Decimal, Decimal] | None:
    """(trigger R, locked R): at +1.5R the stop moves to +0.5R by default.

    ``QF_TREND_LOCK_AT_R`` ("off" disables) and ``QF_TREND_LOCK_R``.
    """
    at = _setting_decimal("QF_TREND_LOCK_AT_R", "1.5", "0.5", "5")
    keep = _setting_decimal("QF_TREND_LOCK_R", "0.5", "0.1", "4")
    if at is None or keep is None or keep >= at:
        return None
    return at, keep


def target_touch_close_enabled() -> bool:
    """Close at market when the chart (bid) touches the target.

    A SELL take profit fills on the ask, so a spread short of the target
    the broker leaves the trade open while the chart shows the target hit.
    ``QF_TREND_TARGET_TOUCH_CLOSE`` (default on).
    """
    return (
        trend_setting("QF_TREND_TARGET_TOUCH_CLOSE") or "on"
    ).strip().lower() not in {
        "off",
        "false",
        "0",
    }


def trail_atr_multiple() -> Decimal | None:
    """Optional H1 trailing stop (``QF_TREND_TRAIL_ATR``, e.g. ``3``); off by
    default. Study: higher R per trade but lower total profit (136R -> 93-122R)."""
    raw = (trend_setting("QF_TREND_TRAIL_ATR") or "").strip()
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except Exception:
        return None
    return value if Decimal("0.5") <= value <= Decimal("10") else None


def allowed_trading_hours_utc() -> set[int]:
    """UTC hours in which NEW trend entries may open (default: all 24).

    ``QF_TREND_TRADING_HOURS_UTC`` takes ranges and single hours, e.g.
    ``0-12,17-21`` or ``7-12`` (end exclusive). Open positions are always
    managed. 2026-12-20 study: all hours gave the most total profit
    (237R vs 192-198R when skipping 12-17 UTC, 77R for London only).
    """
    raw = (trend_setting("QF_TREND_TRADING_HOURS_UTC") or "").strip()
    if not raw:
        return set(range(24))
    hours: set[int] = set()
    try:
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a, b = (int(x) for x in part.split("-", 1))
                if not (0 <= a <= 23 and 1 <= b <= 24):
                    raise ValueError(part)
                hours.update(range(a, b) if a < b else [*range(a, 24), *range(0, b)])
            else:
                h = int(part)
                if not 0 <= h <= 23:
                    raise ValueError(part)
                hours.add(h)
    except ValueError:
        logger.warning("trend_trading_hours_invalid", value=raw)
        return set(range(24))
    return hours or set(range(24))


def classify_cycle_error(exc: BaseException) -> str:
    """Short operator-facing reason for a failed cycle (no orders were sent)."""
    text = f"{type(exc).__name__}: {exc}".lower()
    if any(
        k in text
        for k in (
            "cloudflare",
            "origin_unreachable",
            "circuit open",
            "gateway",
            "connection refused",
            "timed out",
            "not connected",
        )
    ):
        return "GATEWAY_UNREACHABLE"
    if "symbol" in text:
        return "SYMBOL_UNAVAILABLE"
    return f"CYCLE_ERROR:{type(exc).__name__}"


def _flag(name: str, default: bool) -> bool:
    raw = (trend_setting(name) or "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "on", "yes"}


def _int_env(name: str) -> int | None:
    try:
        value = int(float((trend_setting(name) or "").strip()))
    except ValueError:
        return None
    return value if 1 <= value <= 20 else None


def risk_snapshot() -> dict[str, Any]:
    """Active risk limits as the engine sees them, with plain explanations."""
    from app.application.services.equity_peak_store import equity_peak_status
    from app.domain.institutional_trading.owner_live_limits import (
        OWNER_DRAWDOWN_THROTTLE_PCT,
        OWNER_DRAWDOWN_THROTTLE_SCALE,
    )
    from app.domain.institutional_trading.runtime_policy import (
        active_daily_loss_pct,
        active_max_aggregate_open_risk_pct,
        active_max_open_positions,
        active_max_planned_risk_pct,
    )

    def _safe(fn: Any) -> str | None:
        try:
            return str(fn())
        except Exception:
            return None

    return {
        "risk_per_trade_pct": _safe(active_max_planned_risk_pct),
        "daily_loss_stop_pct": _safe(active_daily_loss_pct),
        "max_open_risk_pct": _safe(active_max_aggregate_open_risk_pct),
        "max_open_positions": _safe(active_max_open_positions),
        "drawdown_throttle": (
            f"-{OWNER_DRAWDOWN_THROTTLE_PCT}% from peak -> risk x"
            f"{OWNER_DRAWDOWN_THROTTLE_SCALE}"
        ),
        "loss_streak_pause": "3 losses in a row -> 12 h pause",
        "min_lot_floor": "on" if _flag("QF_TREND_MIN_LOT_FLOOR", False) else "off",
        "entries_suspended_by_admin": _flag("QF_TREND_ENTRIES_SUSPENDED", False),
        "equity_peak": equity_peak_status(),
        "explanations": {
            "risk_per_trade_pct": "Most one trade may lose at its stop (% of equity).",
            "daily_loss_stop_pct": (
                "Today's closed + open losses may not pass this % of the "
                "day-start equity; new trades stop."
            ),
            "max_open_risk_pct": "Most all open trades together may lose.",
            "drawdown_throttle": "This far below the equity peak, risk halves.",
            "min_lot_floor": (
                "Off: if one 0.01 lot costs more than the budget, the trade is skipped."
            ),
        },
    }


def normal_entry_spread(rows: Sequence[dict[str, Any]]) -> Decimal | None:
    """Median spread paid on the last 50 entries (None below 20 samples)."""
    spreads = [
        Decimal(str(r["spread_at_entry"]))
        for r in rows[-50:]
        if r.get("spread_at_entry") is not None
    ]
    spreads = [x for x in spreads if x > 0]
    if len(spreads) < 20:
        return None
    spreads.sort()
    return spreads[len(spreads) // 2]


SEGMENT_MIN_TRADES = 30


def underperforming_segment(
    rows: Sequence[dict[str, Any]], *, hour: int, h1_strong: bool | None
) -> str | None:
    """Name of a clearly losing live segment that applies now, else None.

    ``hour`` < 0 skips the session check; ``h1_strong`` None skips regime.
    """
    from app.domain.institutional_trading.trend_following.health import (
        segment_stats,
        session_of,
    )

    session = session_of(hour)
    groups: dict[str, list[float]] = {}
    for r in rows:
        opened = r.get("opened_at")
        if hour >= 0 and opened is not None and session_of(opened.hour) == session:
            groups.setdefault(f"session:{session}", []).append(float(r["r_multiple"]))
        regime = str(r.get("regime") or "")
        if h1_strong is not None and regime:
            strength = "STRONG" if h1_strong else "WEAK"
            if regime.startswith(strength):
                groups.setdefault(f"regime:{strength}", []).append(
                    float(r["r_multiple"])
                )
    for name, rs in groups.items():
        if len(rs) < SEGMENT_MIN_TRADES:
            continue
        hi = segment_stats(rs)["expectancy_ci95"][1]
        if hi is not None and hi < 0:
            return name
    return None


def _regime_label(h1: Sequence[Any], sig: Any) -> str:
    """STRONG_UP / STRONG_DOWN / WEAK_UP / WEAK_DOWN from the closed H1 bars."""
    direction = "UP" if getattr(sig, "side", 1) == 1 else "DOWN"
    try:
        strength = "STRONG" if strong_trend(list(h1)) else "WEAK"
    except Exception:
        return "UNKNOWN"
    return f"{strength}_{direction}"


def losing_streak(history: Sequence[tuple[datetime, float]]) -> int:
    """Closed losses in a row at the end of ``history`` (oldest first)."""
    run = 0
    for _, r in reversed(history):
        if r < 0:
            run += 1
        else:
            break
    return run


def trend_live_enabled() -> bool:
    return (os.environ.get("QF_LIVE_STRATEGY") or "").strip().lower() == "trend"


def _dec(value: Any) -> Decimal:
    return Decimal(str(value))


def _to_bars(rates: Sequence[Any]) -> list[Bar]:
    return [
        Bar(
            r.open_time,
            float(r.open),
            float(r.high),
            float(r.low),
            float(r.close),
        )
        for r in rates
    ]


def _closed(rates: Sequence[Any]) -> list[Any]:
    """MT5 position 0 is the forming bar: drop it."""
    ordered = sorted(rates or [], key=lambda r: r.open_time)
    return ordered[:-1] if len(ordered) > 1 else []


def _round_price(value: Decimal, digits: int) -> Decimal:
    quantum = Decimal(1).scaleb(-max(int(digits), 0))
    return value.quantize(quantum, rounding=ROUND_HALF_UP)


def signal_key(timeframe: str, bar_time: datetime, side: str) -> str:
    return f"{timeframe}|{bar_time.isoformat()}|{side}"


def _request_id(key: str) -> str:
    return "trend-" + hashlib.sha256(key.encode()).hexdigest()[:24]


class TrendLiveExecutor:
    def __init__(
        self,
        runtime: Any,
        *,
        store: TrendTradeStore | None = None,
    ) -> None:
        self.runtime = runtime
        self.store = store or get_trend_trade_store()
        self.last_diag: dict[str, Any] = {}
        self._symbol: str | None = None
        self.news_calendar: Any | None = None
        self._risk_scale = Decimal("1")
        self._base_risk_pct = Decimal("0")

    # -- helpers ---------------------------------------------------------
    @property
    def adapter(self) -> Any:
        return getattr(self.runtime, "mt5_adapter", None)

    def gold_symbol(self) -> str:
        """The connected broker's own name for USD gold (XAUUSD, GOLD, ...)."""
        return self._resolve_symbol()

    def _resolve_symbol(self) -> str:
        if self._symbol:
            return self._symbol
        from app.domain.institutional_trading.ai_scalping.universe_discovery import (
            catalogue_ordered_candidates,
            fetch_broker_symbol_rows,
        )
        from app.domain.trading.gold_only import (
            canonical_gold_execution_symbol,
            pick_gold_broker_symbol,
        )

        logical = canonical_gold_execution_symbol(None)
        rows = fetch_broker_symbol_rows(self.adapter)
        candidates = catalogue_ordered_candidates(logical, broker_symbol_rows=rows)
        if candidates:
            self._symbol = str(candidates[0])
            return self._symbol
        # Broker names USD gold differently (XM: GOLD). Use the catalogue's
        # own gold code; contract and tick value come from MT5 for sizing.
        alt = pick_gold_broker_symbol(rows)
        if not alt:
            raise RuntimeError("gold symbol not found in broker catalogue")
        self._symbol = alt
        return self._symbol

    def _news_block(self) -> dict[str, Any]:
        """High-impact USD news blackout (30 min before/after) for new entries.

        Uses the configured economic calendar. Without a feed it fails open
        (the spread cap still blocks the spikes around releases).
        """
        try:
            from dataclasses import replace

            from app.domain.institutional_trading.ai_scalping.economic_calendar_adapter import (  # noqa: E501
                build_configured_news_calendar,
            )
            from app.domain.institutional_trading.config import DEFAULT_ITE_CONFIG
            from app.domain.institutional_trading.news_protection import (
                NewsProtection,
            )

            calendar = self.news_calendar
            if calendar is None:
                calendar = build_configured_news_calendar()
            if calendar is None:
                return {"blocked": False, "feed": False}
            status = NewsProtection(
                config=replace(DEFAULT_ITE_CONFIG, news_protection_enabled=True),
                calendar=calendar,
                fail_closed_without_feed=False,
            ).evaluate(as_of=datetime.now(UTC))
            return {
                "blocked": bool(status.blocked),
                "feed": True,
                "reason": status.reason,
                "events": list(status.events),
            }
        except Exception as exc:
            return {"blocked": False, "feed": False, "error": type(exc).__name__}

    def _identity(self) -> tuple[Any, int | None]:
        from app.application.services.account_execution_gate import submit_identity

        return submit_identity(self.runtime.user_id)

    # -- reconciliation --------------------------------------------------
    def reconcile(self, positions: Sequence[Any]) -> list[dict[str, Any]]:
        """Close journal rows whose broker position is gone."""
        open_rows = self.store.open_trades()
        if not open_rows:
            return []
        live_tickets = {int(getattr(p, "ticket", 0) or 0) for p in positions}
        closed: list[dict[str, Any]] = []
        gone = [
            t
            for t in open_rows
            if t.order_ticket and t.order_ticket not in live_tickets
        ]
        if not gone:
            return []
        start = min(t.opened_at for t in gone)
        try:
            deals = list(
                self.adapter.history_deals(
                    date_from=start.replace(microsecond=0),
                    date_to=datetime.now(UTC),
                )
                or []
            )
        except Exception as exc:
            logger.warning("trend_reconcile_deals_failed", error=type(exc).__name__)
            return []
        for trade in gone:
            mine = [
                d
                for d in deals
                if int(getattr(d, "position_id", 0) or 0) == trade.order_ticket
                or int(getattr(d, "order_ticket", 0) or 0) == trade.order_ticket
            ]
            exits = [d for d in mine if "out" in str(getattr(d, "deal_type", ""))]
            if not exits:
                continue
            profit = sum(
                (
                    _dec(getattr(d, "profit", 0) or 0)
                    + _dec(getattr(d, "commission", 0) or 0)
                    + _dec(getattr(d, "swap", 0) or 0)
                    for d in mine
                ),
                _D0,
            )
            risk = trade.planned_risk_usd or _D0
            r_mult = (profit / risk).quantize(Decimal("0.001")) if risk > 0 else None
            closed_at = max(getattr(d, "time", datetime.now(UTC)) for d in exits)
            self.store.update(
                trade.signal_key,
                status=STATUS_CLOSED,
                closed_at=closed_at,
                profit_usd=profit.quantize(Decimal("0.01")),
                r_multiple=r_mult,
            )
            closed.append(
                {
                    "signal_key": trade.signal_key,
                    "profit_usd": str(profit),
                    "r": str(r_mult),
                }
            )
            logger.info(
                "trend_trade_closed",
                signal_key=trade.signal_key,
                profit_usd=str(profit),
                r_multiple=str(r_mult),
            )
        return closed

    # -- open-position management --------------------------------------
    def manage(
        self,
        positions: Sequence[Any],
        *,
        symbol: str,
        bid: Decimal,
        ask: Decimal,
        digits: int,
        user_id: Any,
        login: int | None,
        now: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Manage open trend positions every cycle.

        Target touch -> close at market; 24h time stop (M5/M15); breakeven at
        +1R; profit lock (+0.5R at +1.5R); optional H1 ATR trailing stop.
        The stop only ever moves in the trade's favour.
        """
        port = getattr(self.runtime, "guarded_manage", None)
        if port is None:
            return []
        now = now or datetime.now(UTC)
        by_ticket = {int(getattr(p, "ticket", 0) or 0): p for p in positions}
        actions: list[dict[str, Any]] = []
        spread = ask - bid
        for trade in self.store.open_trades():
            pos = by_ticket.get(int(trade.order_ticket or 0))
            if pos is None or trade.entry is None or trade.stop_loss is None:
                continue
            side = str(getattr(pos, "side", trade.side))
            sign = Decimal(1) if side == "buy" else Decimal(-1)
            entry = _dec(getattr(pos, "open_price", 0) or 0) or trade.entry
            current_sl = _dec(getattr(pos, "stop_loss", 0) or 0)
            current_tp = _dec(getattr(pos, "take_profit", 0) or 0)
            volume = _dec(getattr(pos, "volume", 0) or 0)
            hours = TIME_STOP_HOURS.get(trade.timeframe)
            if hours is not None and now - trade.opened_at >= timedelta(hours=hours):
                result = port.close_position(
                    user_id=user_id,
                    request_id=_request_id(trade.signal_key + "|time"),
                    symbol=symbol,
                    side="sell" if side == "buy" else "buy",
                    position=int(trade.order_ticket or 0),
                    volume=volume,
                    comment=f"{TREND_COMMENT_PREFIX} time",
                    connected=True,
                    login=login,
                )
                actions.append(
                    {
                        "signal_key": trade.signal_key,
                        "action": "time_stop",
                        "outcome": str(getattr(result, "outcome", "")),
                    }
                )
                continue
            target = current_tp if current_tp > 0 else (trade.take_profit or _D0)
            touched = target > 0 and (
                (side == "sell" and bid <= target) or (side == "buy" and bid >= target)
            )
            if touched and target_touch_close_enabled():
                result = port.close_position(
                    user_id=user_id,
                    request_id=_request_id(trade.signal_key + "|tp"),
                    symbol=symbol,
                    side="sell" if side == "buy" else "buy",
                    position=int(trade.order_ticket or 0),
                    volume=volume,
                    comment=f"{TREND_COMMENT_PREFIX} target",
                    connected=True,
                    login=login,
                )
                actions.append(
                    {
                        "signal_key": trade.signal_key,
                        "action": "target_close",
                        "outcome": str(getattr(result, "outcome", "")),
                    }
                )
                logger.warning(
                    "trend_target_touch_close",
                    signal_key=trade.signal_key,
                    outcome=str(getattr(result, "outcome", "")),
                )
                continue
            trigger = breakeven_trigger_r(trade.timeframe)
            if trigger is None:
                continue
            risk = abs(trade.entry - trade.stop_loss)
            if risk <= 0:
                continue
            favourable = (bid - entry) if side == "buy" else (entry - ask)
            if favourable < risk * trigger:
                continue
            new_sl = _round_price(entry + sign * (spread + BREAKEVEN_BUFFER), digits)
            lock = profit_lock()
            if lock is not None and favourable >= risk * lock[0]:
                locked = _round_price(entry + sign * risk * lock[1], digits)
                if (locked - new_sl) * sign > 0:
                    new_sl = locked
            trail = trail_atr_multiple()
            if trail is not None and trade.timeframe == "H1":
                h1_atr = self._h1_atr(symbol)
                if h1_atr > 0:
                    px = bid if side == "buy" else ask
                    trailed = _round_price(px - sign * trail * h1_atr, digits)
                    if (trailed - new_sl) * sign > 0:
                        new_sl = trailed
            already = current_sl > 0 and (current_sl - new_sl) * sign >= 0
            if already:
                continue
            result = port.modify_sltp(
                user_id=user_id,
                request_id=_request_id(trade.signal_key + "|be"),
                symbol=symbol,
                side=side,
                position=int(trade.order_ticket or 0),
                stop_loss=new_sl,
                take_profit=current_tp if current_tp > 0 else trade.take_profit,
                comment=f"{TREND_COMMENT_PREFIX} BE",
                connected=True,
                login=login,
                current_stop_loss=current_sl if current_sl > 0 else None,
                take_profit_changed=False,
            )
            actions.append(
                {
                    "signal_key": trade.signal_key,
                    "action": "breakeven",
                    "new_sl": str(new_sl),
                    "outcome": str(getattr(result, "outcome", "")),
                }
            )
            logger.warning(
                "trend_breakeven",
                signal_key=trade.signal_key,
                new_sl=str(new_sl),
                outcome=str(getattr(result, "outcome", "")),
            )
        return actions

    def _h1_atr(self, symbol: str) -> Decimal:
        from app.domain.market_data.timeframe import Timeframe

        try:
            bars = _to_bars(
                _closed(self.adapter.copy_rates_from_pos(symbol, Timeframe.H1, 0, 60))
            )
            return Decimal(str(atr(bars, ATR_PERIOD)[-1])) if bars else _D0
        except Exception:
            return _D0

    # -- one cycle -------------------------------------------------------
    def run_once(self) -> dict[str, Any]:
        diag: dict[str, Any] = {
            "at": datetime.now(UTC).isoformat(),
            "strategy": "trend_following",
            "action": "none",
        }
        self.last_diag = diag
        if self.adapter is None:
            diag["reason"] = "MT5_ADAPTER_UNAVAILABLE"
            return diag

        from app.application.services.equity_peak_store import observe_equity_peak
        from app.application.services.runtime_policy_store import install_cycle_policy
        from app.domain.institutional_trading.operations.quantforg_position_cap import (
            QUANTFORG_MAGIC,
            filter_quantforg_positions,
        )
        from app.domain.institutional_trading.owner_live_limits import (
            max_aggregate_risk_usd,
            max_planned_risk_usd,
            owner_authorized_max_lot,
            price_unit_value,
            resolve_entry_commission,
        )
        from app.domain.institutional_trading.runtime_policy import (
            active_max_open_positions,
            active_max_planned_risk_pct,
            active_max_spread,
            active_min_reward_risk,
            drawdown_risk_scale,
            set_risk_scale,
        )
        from app.domain.market_data.timeframe import Timeframe

        user_id, login = self._identity()
        policy = install_cycle_policy(user_id)
        diag["policy_version"] = getattr(policy, "version", None)
        adapter = self.adapter

        account = adapter.account_info()
        equity = _dec(getattr(account, "equity", 0) or 0)
        diag["equity"] = str(equity)
        if equity <= 0:
            diag["reason"] = "EQUITY_UNAVAILABLE"
            return diag
        positions = list(adapter.list_positions() or [])
        diag["closed_now"] = self.reconcile(positions)

        symbol = self._resolve_symbol()
        diag["symbol"] = symbol
        tick = adapter.latest_tick(symbol)
        bid, ask = _dec(tick.bid), _dec(tick.ask)
        spread = ask - bid
        diag["spread"] = str(spread)
        if bid <= 0 or ask <= 0 or spread < 0:
            diag["reason"] = "QUOTE_UNAVAILABLE"
            return diag
        info = adapter.symbol_info(symbol)
        digits = int(getattr(info, "digits", 2) or 2)
        diag["managed"] = self.manage(
            positions,
            symbol=symbol,
            bid=bid,
            ask=ask,
            digits=digits,
            user_id=user_id,
            login=login,
        )

        # Open trades are managed above even when no new entry may open.
        try:
            peak, peak_known = observe_equity_peak(equity)
        except Exception:
            peak, peak_known = None, False
        diag["equity_peak"] = str(peak) if peak is not None else None
        if not peak_known:
            # Unknown high-water mark: the drawdown throttle cannot be checked,
            # so no new entries (fail closed; existing positions are untouched).
            diag["reason"] = "EQUITY_PEAK_UNAVAILABLE"
            return diag
        set_risk_scale(Decimal("1"))
        self._base_risk_pct = active_max_planned_risk_pct()
        scale = drawdown_risk_scale(equity, peak, peak_known=peak_known)
        set_risk_scale(scale)
        self._risk_scale = scale
        diag["risk_scale"] = str(scale)

        if not getattr(policy, "ok", False):
            diag["reason"] = "RUNTIME_POLICY_UNAVAILABLE"
            return diag

        health = health_lifecycle(
            self.store.closed_history(300),
            now=datetime.now(UTC),
            cooldown_days=_int_env("QF_TREND_HEALTH_COOLDOWN_DAYS") or COOLDOWN_DAYS,
        )
        diag["health"] = health
        self._health_alert(health["status"])
        if _flag("QF_TREND_ENTRIES_SUSPENDED", False):
            # Owner switch in the Admin Portal: stop NEW trend entries only.
            # Open positions keep their broker stop and target.
            diag["reason"] = "STRATEGY_SUSPENDED_BY_ADMIN"
            return diag
        if not health["entries_allowed"]:
            diag["reason"] = "STRATEGY_HEALTH_PAUSE"
            return diag

        history = self.store.closed_history(300)
        cooldown = (
            loss_streak_cooldown_until(history)
            if _flag("QF_TREND_LOSS_PAUSE", True)
            else None
        )
        if cooldown is not None and datetime.now(UTC) < cooldown:
            diag["reason"] = "LOSS_STREAK_COOLDOWN"
            diag["cooldown_until"] = cooldown.isoformat()
            return diag
        curve_scale = (
            Decimal(str(equity_curve_scale([r for _, r in history])))
            if _flag("QF_TREND_EQUITY_MA", True)
            else Decimal("1")
        )
        streak_scale = Decimal("1")
        reduce_after = _int_env("QF_TREND_REDUCE_AFTER_LOSSES")
        if reduce_after and losing_streak(history) >= reduce_after:
            streak_scale = Decimal("0.5")
        health_scale = Decimal(str(health["risk_scale"]))
        diag["health_scale"] = str(health_scale)
        combined = scale * curve_scale * streak_scale * health_scale
        if combined < scale:
            set_risk_scale(combined)
            self._risk_scale = combined
        diag["equity_curve_scale"] = str(curve_scale)
        diag["loss_streak_scale"] = str(streak_scale)

        ours = filter_quantforg_positions(positions)
        max_pos = active_max_open_positions()
        diag["open_positions"] = len(ours)
        if len(ours) >= max_pos:
            diag["reason"] = f"MAX_POSITIONS_{max_pos}"
            return diag

        if datetime.now(UTC).hour not in allowed_trading_hours_utc():
            diag["reason"] = "OUTSIDE_TRADING_HOURS"
            return diag

        news = self._news_block()
        diag["news"] = news
        if news.get("blocked"):
            diag["reason"] = "HIGH_IMPACT_NEWS"
            return diag

        if spread > active_max_spread():
            diag["reason"] = "SPREAD_ABOVE_MAX"
            return diag

        # Spread-aware entry: wait while the spread is far above what our own
        # recent entries paid (e.g. around rollover). Needs 20+ samples.
        history_rows = closed_rows(self.store, limit=200)
        if _flag("QF_TREND_SPREAD_AWARE", True):
            normal = normal_entry_spread(history_rows)
            diag["normal_spread"] = str(normal) if normal is not None else None
            if normal is not None and spread > normal * 2:
                diag["reason"] = "SPREAD_ABOVE_NORMAL"
                return diag

        # Adaptive segments: skip a session or H1 regime strength whose OWN
        # live results are clearly negative (30+ trades, 95% interval of the
        # mean R entirely below zero). Backtests do not decide this.
        if _flag("QF_TREND_ADAPTIVE_SEGMENTS", True):
            weak = underperforming_segment(
                history_rows, hour=datetime.now(UTC).hour, h1_strong=None
            )
            if weak:
                diag["reason"] = "SEGMENT_UNDERPERFORMING"
                diag["segment"] = weak
                return diag

        money = price_unit_value(
            contract_size=_dec(getattr(info, "contract_size", 0) or 0),
            tick_size=getattr(info, "tick_size", None),
            tick_value=getattr(info, "tick_value", None),
        )
        min_lot = _dec(getattr(info, "volume_min", "0.01"))
        lot_step = _dec(getattr(info, "volume_step", "0.01"))
        max_lot = owner_authorized_max_lot(_dec(getattr(info, "volume_max", "100")))
        commission = resolve_entry_commission(symbol, None)
        if commission is None:
            diag["reason"] = "COMMISSION_UNKNOWN"
            return diag

        h1 = _to_bars(
            _closed(adapter.copy_rates_from_pos(symbol, Timeframe.H1, 0, BARS_TO_LOAD))
        )
        if _flag("QF_TREND_ADAPTIVE_SEGMENTS", True) and len(h1) >= MIN_BARS:
            try:
                h1_strong = bool(strong_trend(list(h1)))
            except Exception:
                h1_strong = None
            weak = underperforming_segment(
                [r for r in history_rows if r.get("regime")],
                hour=-1,
                h1_strong=h1_strong,
            )
            if weak:
                diag["reason"] = "SEGMENT_UNDERPERFORMING"
                diag["segment"] = weak
                return diag
        risk_pct = active_max_planned_risk_pct()
        h1_atr = atr(h1, ATR_PERIOD)[-1] if len(h1) >= MIN_BARS else 0.0
        h1_min_lot_loss = (
            (Decimal(str(STOP_ATR * h1_atr)) + spread + Decimal(str(SLIPPAGE))) * money
        ) * min_lot + commission
        timeframe = timeframe_for_equity(
            float(equity),
            h1_min_lot_loss=float(h1_min_lot_loss),
            risk_pct=float(risk_pct),
        )
        # Highest-quality timeframe first (H1, then M15, then M5).
        candidates = sorted({timeframe} | extra_timeframes(), key=_TF_ORDER.index)
        # H1 on smaller accounts: the widest stop multiple whose 1 x min-lot
        # loss fits the per-trade budget (2.0 -> 1.5 -> 1.0 x ATR).
        h1_stop_mult = Decimal(str(STOP_ATR)) if timeframe == "H1" else None
        if "H1" in candidates and timeframe != "H1":
            budget_now = max_planned_risk_usd(equity)
            for mult in H1_ADAPTIVE_STOP_MULTIPLES:
                loss = (
                    (mult * Decimal(str(h1_atr)) + spread + Decimal(str(SLIPPAGE)))
                    * money
                ) * min_lot + commission
                if h1_atr > 0 and loss <= budget_now:
                    h1_stop_mult = mult
                    break
            if h1_stop_mult is None:
                candidates = [tf for tf in candidates if tf != "H1"]
        diag["h1_stop_atr"] = str(h1_stop_mult) if h1_stop_mult else None
        diag["timeframe"] = timeframe
        diag["timeframes"] = candidates
        bars_by_tf: dict[str, list[Bar]] = {"H1": h1}

        def _bars(tf: str) -> list[Bar]:
            if tf not in bars_by_tf:
                tf_enum = {"M15": Timeframe.M15, "M5": Timeframe.M5}[tf]
                bars_by_tf[tf] = _to_bars(
                    _closed(
                        adapter.copy_rates_from_pos(symbol, tf_enum, 0, BARS_TO_LOAD)
                    )
                )
            return bars_by_tf[tf]

        sig = None
        bars: list[Bar] = []
        reasons: list[str] = []
        for tf in candidates:
            tf_bars = _bars(tf)
            if len(tf_bars) < MIN_BARS:
                reasons.append(f"INSUFFICIENT_{tf}_BARS")
                continue
            cand = latest_signal(tf_bars, timeframe=tf)
            if cand is None:
                reasons.append("NO_SIGNAL")
                continue
            if not confirmations_ok(
                cand,
                h1_bars=h1,
                m15_bars=_bars("M15") if tf == "M5" else None,
            ):
                reasons.append(
                    "H1_TREND_DISAGREES" if tf == "M15" else f"{tf}_NOT_CONFIRMED"
                )
                continue
            if tf == "M15" and _flag("QF_TREND_M15_QUALITY", True):
                if "H1_LONG" not in bars_by_tf:
                    bars_by_tf["H1_LONG"] = _to_bars(
                        _closed(
                            adapter.copy_rates_from_pos(
                                symbol, Timeframe.H1, 0, H1_BARS_FOR_H4
                            )
                        )
                    )
                ok, why = m15_quality_ok(
                    cand, m15_bars=tf_bars, h1_bars=bars_by_tf["H1_LONG"]
                )
                if not ok:
                    reasons.append(why)
                    continue
            cand_side = "buy" if cand.side == 1 else "sell"
            if self.store.exists(signal_key(tf, cand.signal_bar_time, cand_side)):
                reasons.append("SIGNAL_ALREADY_HANDLED")
                continue
            if (
                tf == "H1"
                and h1_stop_mult is not None
                and h1_stop_mult != Decimal(str(STOP_ATR))
            ):
                cand = replace(cand, stop_distance=float(h1_stop_mult) * cand.atr)
            sig, bars, timeframe = cand, tf_bars, tf
            break
        if sig is None:
            diag["reason"] = (
                reasons[0]
                if len(set(reasons)) == 1
                else (next((r for r in reasons if r != "NO_SIGNAL"), "NO_SIGNAL"))
            )
            return diag
        diag["timeframe"] = timeframe
        side = "buy" if sig.side == 1 else "sell"
        key = signal_key(timeframe, sig.signal_bar_time, side)
        diag["signal"] = {"key": key, "side": side, "stop": round(sig.stop_distance, 3)}
        if self.store.exists(key):
            diag["reason"] = "SIGNAL_ALREADY_HANDLED"
            return diag

        stop = Decimal(str(sig.stop_distance))
        entry = ask if side == "buy" else bid
        last_close = Decimal(str(bars[-1].close))
        chase = (entry - last_close) * (1 if side == "buy" else -1)
        if chase > stop * MAX_CHASE_STOP_FRACTION:
            diag["reason"] = "BREAKOUT_ALREADY_EXTENDED"
            self._record_skip(key, sig, side, "BREAKOUT_ALREADY_EXTENDED")
            return diag

        net_rr = (stop * Decimal(str(TARGET_R)) - spread) / (stop + spread)
        if net_rr < active_min_reward_risk():
            diag["reason"] = "NET_RR_BELOW_FLOOR"
            return diag

        # Customers' own MT5 accounts get the same signal (each sized from
        # its own equity at order time). Never blocks the owner's trade.
        try:
            from app.application.services.customer_signal_fanout import (
                fan_out_signal,
            )

            _sgn = Decimal(1) if side == "buy" else Decimal(-1)
            diag["customer_fanout"] = fan_out_signal(
                signal_key=key,
                symbol=str(symbol),
                side=side,
                entry=entry,
                stop_loss=_round_price(entry - _sgn * stop, digits),
                take_profit=_round_price(
                    entry + _sgn * stop * Decimal(str(TARGET_R)), digits
                ),
                timeframe=timeframe,
            )
        except Exception as exc:
            logger.warning("customer_signal_fanout_failed", error=type(exc).__name__)

        open_risk = _D0
        for pos in ours:
            sl = _dec(getattr(pos, "stop_loss", 0) or 0)
            op = _dec(getattr(pos, "open_price", 0) or 0)
            vol = _dec(getattr(pos, "volume", 0) or 0)
            if sl > 0 and op > 0:
                worst = (op - sl) if str(pos.side) == "buy" else (sl - op)
                open_risk += max(worst, _D0) * money * vol
            else:
                open_risk += max_planned_risk_usd(equity)  # unknown stop: assume full
        remaining = max_aggregate_risk_usd(equity) - open_risk
        budget = min(max_planned_risk_usd(equity), remaining)
        diag["risk_budget_usd"] = str(budget)
        plan = size_lots(
            budget_usd=budget,
            stop_distance=stop,
            spread=spread,
            slippage=Decimal(str(SLIPPAGE)),
            money_per_unit_per_lot=money,
            commission_per_order=commission,
            min_lot=min_lot,
            lot_step=lot_step,
            max_lot=max_lot,
        )
        if (
            not plan.ok
            and plan.reason == "MIN_LOT_ABOVE_RISK_BUDGET"
            and self._risk_scale < 1
            and _flag("QF_TREND_MIN_LOT_FLOOR", False)
        ):
            # Min-lot floor: an ALTERNATIVE risk policy the owner must turn on
            # in the Admin Portal (default off = reject the trade). When on, a
            # REDUCED risk (drawdown, loss streak, equity curve) may still
            # trade one minimum lot, but only if that lot fits the owner's
            # full per-trade maximum and the open-book limit. It never goes
            # above the configured maximum risk per trade.
            full_pct = self._base_risk_pct
            full_budget = min(equity * full_pct / Decimal(100), remaining)
            floor = size_lots(
                budget_usd=full_budget,
                stop_distance=stop,
                spread=spread,
                slippage=Decimal(str(SLIPPAGE)),
                money_per_unit_per_lot=money,
                commission_per_order=commission,
                min_lot=min_lot,
                lot_step=lot_step,
                max_lot=min_lot,
            )
            if floor.ok:
                plan = floor
                diag["min_lot_floor"] = True
                set_risk_scale(Decimal("1"))  # the OMS checks the same budget
        if not plan.ok and plan.reason == "MIN_LOT_ABOVE_RISK_BUDGET" and not ours:
            from app.domain.multi_account.small_account import min_lot_allowance_pct

            allow = min_lot_allowance_pct(min_lot, min_lot)
            if allow is not None:
                small = size_lots(
                    budget_usd=equity * allow / Decimal(100),
                    stop_distance=stop,
                    spread=spread,
                    slippage=Decimal(str(SLIPPAGE)),
                    money_per_unit_per_lot=money,
                    commission_per_order=commission,
                    min_lot=min_lot,
                    lot_step=lot_step,
                    max_lot=min_lot,
                )
                if small.ok:
                    plan = small
                    diag["small_account_min_lot"] = True
        if not plan.ok:
            diag["reason"] = plan.reason
            diag["min_lot_risk_usd"] = str(plan.planned_risk_usd)
            return diag

        sign = Decimal(1) if side == "buy" else Decimal(-1)
        sl_px = _round_price(entry - sign * stop, digits)
        tp_px = _round_price(entry + sign * stop * Decimal(str(TARGET_R)), digits)
        request_id = _request_id(key)
        trade = TrendTrade(
            signal_key=key,
            timeframe=timeframe,
            side=side,
            signal_bar_time=sig.signal_bar_time,
            request_id=request_id,
            status=STATUS_PENDING,
            volume=plan.lots,
            entry=entry,
            stop_loss=sl_px,
            take_profit=tp_px,
            planned_risk_usd=plan.planned_risk_usd,
            regime=_regime_label(h1, sig),
            spread_at_entry=spread,
            news_window=(
                "NEAR_NEWS"
                if news.get("events")
                else ("CLEAR" if news.get("feed") else "UNKNOWN")
            ),
        )
        if not self.store.claim(trade):
            diag["reason"] = "SIGNAL_ALREADY_HANDLED"
            return diag

        from app.application.services.institutional_execution_engine import (
            parse_order_intent,
        )

        intent = parse_order_intent(
            symbol=symbol,
            side=side,
            order_type="market",
            volume=str(plan.lots),
            stop_loss=str(sl_px),
            take_profit=str(tp_px),
            magic=QUANTFORG_MAGIC,
            comment=f"{TREND_COMMENT_PREFIX} {timeframe}",
            plan_price=str(entry),
        )
        port = getattr(self.runtime, "guarded_submit", None)
        if port is None:
            self.store.update(key, status=STATUS_REJECTED, message="NO_SUBMIT_PORT")
            diag["reason"] = "NO_SUBMIT_PORT"
            return diag
        try:
            result = port.submit_market(
                user_id=user_id,
                request_id=request_id,
                intent=intent,
                connected=True,
                login=login,
            )
        except Exception as exc:
            self.store.update(
                key,
                status=STATUS_REJECTED,
                message=f"submit_error:{type(exc).__name__}",
            )
            logger.exception("trend_submit_failed", signal_key=key)
            diag["reason"] = "SUBMIT_ERROR"
            return diag
        outcome = str(getattr(result, "outcome", "") or "")
        ticket = getattr(result, "order_ticket", None) or getattr(
            result, "deal_ticket", None
        )
        message = str(getattr(result, "message", "") or "")[:300]
        if outcome == "success" and ticket:
            fill = getattr(result, "price", None) or getattr(result, "fill_price", None)
            extra: dict[str, Any] = {}
            try:
                if fill:
                    fill_d = _dec(fill)
                    extra["fill_price"] = fill_d
                    # adverse slippage in $/oz (positive = worse than requested)
                    extra["slippage"] = (
                        (fill_d - entry) if side == "buy" else (entry - fill_d)
                    ).quantize(Decimal("0.001"))
            except Exception:
                extra = {}
            self.store.update(
                key,
                status=STATUS_OPEN,
                order_ticket=int(ticket),
                message=message,
                **extra,
            )
            diag["action"] = "submitted"
        else:
            self.store.update(key, status=STATUS_REJECTED, message=message or outcome)
            diag["action"] = "rejected"
        diag["order"] = {
            "side": side,
            "volume": str(plan.lots),
            "entry": str(entry),
            "sl": str(sl_px),
            "tp": str(tp_px),
            "planned_risk_usd": str(plan.planned_risk_usd),
            "outcome": outcome,
            "message": message,
        }
        logger.warning(
            "trend_order_result",
            signal_key=key,
            outcome=outcome,
            volume=str(plan.lots),
            planned_risk_usd=str(plan.planned_risk_usd),
        )
        return diag

    def _record_skip(self, key: str, sig: Any, side: str, reason: str) -> None:
        """Mark a signal as handled so it is not chased on later cycles."""
        self.store.claim(
            TrendTrade(
                signal_key=key,
                timeframe=sig.timeframe,
                side=side,
                signal_bar_time=sig.signal_bar_time,
                request_id=_request_id(key),
                status=STATUS_REJECTED,
                message=reason,
            )
        )

    def _health_alert(self, status: str) -> None:
        """Telegram operator alert when the health status changes."""
        previous = getattr(self, "_last_health_status", None)
        self._last_health_status = status
        if previous is None or previous == status:
            return
        logger.warning("trend_health_status_changed", old=previous, new=status)
        try:
            from app.application.services.operator_alerts import get_operator_watch

            watch = get_operator_watch()
            if watch is not None:
                watch.alerter.alert(
                    "strategy_health",
                    f"QuantForg trend strategy health: {previous} -> {status}",
                    key=f"trend_health_{status}",
                )
        except Exception as exc:
            logger.warning("trend_health_alert_failed", error=type(exc).__name__)

    def report(self) -> dict[str, Any]:
        recent = self.store.recent(100)
        return {
            "enabled": trend_live_enabled(),
            "strategy": "trend_following",
            "rules": {
                "trend": "EMA50 vs EMA200",
                "entry": "close beyond 20-bar high/low on a closed bar",
                "stop": f"{STOP_ATR} x ATR({ATR_PERIOD})",
                "h1_trend_strength": "|EMA50 - EMA200| >= 1 x ATR",
                "breakeven": "H1 at +1R",
                "time_stop": "M15 24h",
                "m15_confirmation": "H1 EMA50/200 regime must agree",
                "trading_hours_utc": sorted(allowed_trading_hours_utc()),
                "extra_timeframes": sorted(extra_timeframes()),
                "h1_trail_atr": str(trail_atr_multiple() or "off"),
                "target": f"{TARGET_R}R",
            },
            "risk": risk_snapshot(),
            "health": strategy_health(self.store.closed_r_multiples(50)),
            "health_v2": health_report(
                closed_rows(self.store),
                now=datetime.now(UTC),
                cooldown_days=_int_env("QF_TREND_HEALTH_COOLDOWN_DAYS")
                or COOLDOWN_DAYS,
            ),
            "last_cycle": self.last_diag,
            "trades": [t.to_dict() for t in recent],
        }


_EXECUTOR: TrendLiveExecutor | None = None


def get_trend_executor(runtime: Any | None = None) -> TrendLiveExecutor | None:
    global _EXECUTOR
    if _EXECUTOR is None and runtime is not None:
        _EXECUTOR = TrendLiveExecutor(runtime)
    return _EXECUTOR


# A cycle runs every 30 s by default; ten missed cycles means it stopped.
_LOOP_STALE_AFTER_CYCLES = 10


def _loop_interval_seconds() -> float:
    try:
        interval = float(
            os.environ.get("QF_TREND_INTERVAL_SECONDS") or DEFAULT_INTERVAL_SECONDS
        )
    except ValueError:
        interval = DEFAULT_INTERVAL_SECONDS
    return max(10.0, interval)


def trend_loop_status(now: datetime | None = None) -> dict[str, Any] | None:
    """State of the robot loop for status pages. None when trend is not live.

    In trend mode the legacy orchestrator is off on purpose, so its scheduler
    always reads as stalled. This loop is the one that trades.
    """
    if not trend_live_enabled():
        return None
    now = now or datetime.now(UTC)
    executor = get_trend_executor()
    diag = dict(executor.last_diag) if executor is not None else {}
    try:
        last = datetime.fromisoformat(str(diag.get("at")))
    except ValueError:
        return {"worker_state": "STARTING", "scheduler_state": "STARTING"}
    age = (now - last).total_seconds()
    out: dict[str, Any] = {
        "last_cycle_at": last.isoformat(),
        "last_error": None,
    }
    if age > _loop_interval_seconds() * _LOOP_STALE_AFTER_CYCLES:
        out |= {"worker_state": "ERROR", "scheduler_state": "SCHEDULER_STALLED"}
    elif diag.get("reason") == "GATEWAY_UNREACHABLE":
        out |= {"worker_state": "DEGRADED", "scheduler_state": "RUNNING"}
        out["last_error"] = "GATEWAY_UNREACHABLE"
    else:
        out |= {
            "worker_state": "RUNNING",
            "scheduler_state": "RUNNING",
            "recovery_state": "CLEAR",
        }
    return out


def resume_live_if_safe() -> None:
    """Let the owner's auto-resume setting act after a restart or safety pause.

    The legacy orchestrator used to trigger this check; it is off in trend
    mode, so Live stayed PAUSED after every deploy. The check itself is
    unchanged: it needs LIVE_AUTO_RESUME_ENABLED, never reverses an owner
    pause, and requires every activation probe to pass.
    """
    try:
        from app.application.services.live_trading_control_service import (
            resume_live_trading_after_safe_recovery,
        )

        resume_live_trading_after_safe_recovery()
    except Exception as exc:
        logger.warning("trend_live_resume_check_failed", error=type(exc).__name__)


async def trend_live_loop(runtime: Any) -> None:
    """Background loop. One cycle at a time; errors never stop the loop."""
    executor = get_trend_executor(runtime)
    assert executor is not None
    interval = _loop_interval_seconds()
    logger.warning("trend_live_loop_started", interval_seconds=interval)
    while True:
        started = time.monotonic()
        try:
            await asyncio.to_thread(resume_live_if_safe)
            diag = await asyncio.to_thread(executor.run_once)
            if diag.get("action") != "none":
                logger.warning("trend_cycle", **{k: str(v) for k, v in diag.items()})
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            reason = classify_cycle_error(exc)
            executor.last_diag = {
                "at": datetime.now(UTC).isoformat(),
                "action": "none",
                "reason": reason,
                "detail": str(exc)[:240],
            }
            logger.warning(
                "trend_cycle_failed",
                reason=reason,
                error_type=type(exc).__name__,
                detail=str(exc)[:240],
            )
        await asyncio.sleep(max(1.0, interval - (time.monotonic() - started)))
