"""Trend-strategy signals for the Signals page (works without the MT5 gateway).

Bars come from Twelve Data (XAU/USD), so subscribers still see the strategy's
current setup when the trading PC is offline. Same rules as the live executor
(engine.py): H1 trend-strength filter, M15 needs H1 agreement, 2 x ATR stop,
2R target. Prices are reference levels; the executor trades at broker prices.

Requests are budgeted: M15 is refreshed once per closed 15-minute bar and H1
once per closed hour (~120 Twelve Data calls a day).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from app.domain.institutional_trading.trend_following.engine import (
    H1_BARS_FOR_H4,
    MIN_BARS,
    TARGET_R,
    Bar,
    TrendSignal,
    higher_timeframe_agrees,
    m15_quality_ok,
    regime,
    signal_at,
)
from core.logging import get_logger

logger = get_logger(__name__)

_TF_MINUTES = {"M15": 15, "H1": 60}
_LOOKBACK_BARS = {"M15": 16, "H1": 8}  # how long a signal stays on the board
_FETCH = 320
# H1 also feeds the H4 trend of the M15 quality filter (same call, more rows).
_FETCH_BY_TF = {"M15": _FETCH, "H1": H1_BARS_FOR_H4}

BarFetcher = Callable[[str, int], list[Bar]]


def _twelve_fetch(timeframe: str, count: int) -> list[Bar]:
    from app.application.services.public_market_feed import (
        _TF_TO_TWELVE,
        provider_symbol_for,
    )
    from app.infrastructure.intelligence.runtime import ProviderRuntime
    from core.config.settings import get_settings

    api_key = (getattr(get_settings(), "twelvedata_api_key", "") or "").strip()
    if not api_key:
        raise RuntimeError("TWELVEDATA_API_KEY not configured")
    data = ProviderRuntime(timeout_seconds=10.0).get_json(
        "https://api.twelvedata.com/time_series",
        params={
            "symbol": provider_symbol_for("XAUUSD"),
            "interval": _TF_TO_TWELVE[timeframe],
            "outputsize": str(count),
            "apikey": api_key,
            "order": "ASC",
            "timezone": "UTC",
        },
    )
    if not isinstance(data, dict) or data.get("status") == "error":
        raise RuntimeError("twelvedata_error")
    bars: list[Bar] = []
    for row in data.get("values") or []:
        try:
            t = datetime.fromisoformat(str(row["datetime"]).replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=UTC)
            bars.append(
                Bar(
                    t,
                    float(row["open"]),
                    float(row["high"]),
                    float(row["low"]),
                    float(row["close"]),
                )
            )
        except (KeyError, ValueError, TypeError):
            continue
    return bars


def _mt5_fetch(timeframe: str, count: int) -> list[Bar]:
    """The same bars from the platform's own MT5, in UTC. Read-only.

    MT5 stamps bars with the server's wall clock, so they are shifted by the
    observed broker offset. Without that offset the bars are refused: a signal
    dated hours wrong is worse than no signal.
    """
    from app.application.services.trend_live_executor import get_trend_executor
    from app.domain.institutional_trading import broker_clock
    from app.domain.market_data.timeframe import Timeframe

    executor = get_trend_executor()
    if executor is None or executor.adapter is None:
        raise RuntimeError("mt5_unavailable")
    offset = broker_clock.offset()
    if offset is None:
        raise RuntimeError("mt5_server_clock_unknown")
    rates = executor.adapter.copy_rates_from_pos(
        executor.gold_symbol(), Timeframe[timeframe], 0, count
    )
    if not rates:
        raise RuntimeError("mt5_no_bars")
    return [
        Bar(
            r.open_time - offset,
            float(r.open),
            float(r.high),
            float(r.low),
            float(r.close),
        )
        for r in sorted(rates, key=lambda r: r.open_time)
    ]


def fetch_bars(timeframe: str, count: int) -> list[Bar]:
    """Twelve Data first; the platform's MT5 when it fails or returns nothing."""
    try:
        bars = _twelve_fetch(timeframe, count)
        if bars:
            return bars
        reason = "empty"
    except Exception as exc:
        reason = type(exc).__name__
    logger.info("trend_bars_mt5_fallback", timeframe=timeframe, twelvedata=reason)
    return _mt5_fetch(timeframe, count)


def closed_bars(bars: Sequence[Bar], timeframe: str, now: datetime) -> list[Bar]:
    span = timedelta(minutes=_TF_MINUTES[timeframe])
    return [b for b in bars if b.open_time + span <= now]


def _outcome(sig: TrendSignal, entry: float, later: Sequence[Bar]) -> str:
    stop = entry - sig.side * sig.stop_distance
    target = entry + sig.side * sig.stop_distance * sig.target_r
    for b in later:
        if (sig.side == 1 and b.low <= stop) or (sig.side == -1 and b.high >= stop):
            return "STOPPED"
        if (sig.side == 1 and b.high >= target) or (sig.side == -1 and b.low <= target):
            return "TARGET_HIT"
    return "ACTIVE"


def latest_setup(
    m15: Sequence[Bar], h1: Sequence[Bar], now: datetime
) -> dict[str, Any]:
    """Most recent signal still on the board (H1 first, then M15) or WAIT."""
    m15c = closed_bars(m15, "M15", now)
    h1c = closed_bars(h1, "H1", now)
    best: dict[str, Any] | None = None
    for tf, bars in (("H1", h1c), ("M15", m15c)):
        if len(bars) < MIN_BARS + 1:
            continue
        cache: dict[str, list[float]] = {}
        span = timedelta(minutes=_TF_MINUTES[tf])
        start = max(MIN_BARS - 1, len(bars) - _LOOKBACK_BARS[tf])
        for i in range(len(bars) - 1, start - 1, -1):
            sig = signal_at(bars, i, timeframe=tf, _cache=cache)
            if sig is None:
                continue
            if tf == "M15":
                close_t = bars[i].open_time + span
                htf = [b for b in h1c if b.open_time + timedelta(hours=1) <= close_t]
                if not higher_timeframe_agrees(sig, htf):
                    continue
                if (
                    _quality_on()
                    and not m15_quality_ok(sig, m15_bars=bars[: i + 1], h1_bars=htf)[0]
                ):
                    continue
            entry = bars[i + 1].open if i + 1 < len(bars) else bars[i].close
            status = _outcome(sig, entry, bars[i + 1 :])
            best = {
                "timeframe": tf,
                "side": sig.side,
                "signal_time": (bars[i].open_time + span).isoformat(),
                "entry": entry,
                "stop_loss": entry - sig.side * sig.stop_distance,
                "take_profit": entry + sig.side * sig.stop_distance * TARGET_R,
                "status": status,
                "atr": sig.atr,
            }
            break
        if best is not None:
            break
    trend = regime(h1c) if len(h1c) >= MIN_BARS else "NONE"
    last = (m15c or h1c)[-1].close if (m15c or h1c) else None
    return {"setup": best, "h1_regime": trend, "last_price": last}


def _quality_on() -> bool:
    """Same owner switch as the live executor (default on)."""
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = (trend_setting("QF_TREND_M15_QUALITY") or "").strip().lower()
    except Exception:
        raw = ""
    return raw not in {"0", "false", "off", "no"}


class TrendSignalFeed:
    """Cached feed; one refresh per closed bar per timeframe."""

    def __init__(self, fetch: BarFetcher | None = None) -> None:
        self._fetch = fetch or fetch_bars
        self._lock = threading.Lock()
        self._bars: dict[str, list[Bar]] = {}
        self._fetched_slot: dict[str, int] = {}
        self._last_error: str | None = None

    def _slot(self, tf: str, now: datetime) -> int:
        return int(now.timestamp() // (_TF_MINUTES[tf] * 60))

    def refresh(self, now: datetime | None = None) -> None:
        now = now or datetime.now(UTC)
        for tf in ("H1", "M15"):
            slot = self._slot(tf, now)
            if self._fetched_slot.get(tf) == slot and self._bars.get(tf):
                continue
            try:
                self._bars[tf] = self._fetch(tf, _FETCH_BY_TF.get(tf, _FETCH))
                self._fetched_slot[tf] = slot
                self._last_error = None
            except Exception as exc:
                self._last_error = f"{type(exc).__name__}: {exc}"[:200]
                logger.warning("trend_signal_feed_fetch_failed", timeframe=tf)

    def bars(self) -> tuple[list[Bar], list[Bar]]:
        """Copies of the cached M15 and H1 bars (refresh() fills them)."""
        with self._lock:
            return list(self._bars.get("M15") or []), list(self._bars.get("H1") or [])

    def snapshot(self, now: datetime | None = None) -> dict[str, Any]:
        now = now or datetime.now(UTC)
        with self._lock:
            self.refresh(now)
            m15 = self._bars.get("M15") or []
            h1 = self._bars.get("H1") or []
            result = latest_setup(m15, h1, now)
            result["error"] = self._last_error
            result["as_of"] = now.replace(microsecond=0).isoformat()
            return result


_FEED: TrendSignalFeed | None = None
_FEED_LOCK = threading.Lock()


def get_trend_signal_feed() -> TrendSignalFeed:
    global _FEED
    with _FEED_LOCK:
        if _FEED is None:
            _FEED = TrendSignalFeed()
        return _FEED


def _explain(snap: dict[str, Any]) -> str:
    setup = snap.get("setup")
    trend = snap.get("h1_regime")
    if not setup:
        if trend in {"UP", "DOWN"}:
            word = "up" if trend == "UP" else "down"
            return (
                f"Gold is in an H1 {word}-trend. Waiting for a closed-bar breakout "
                "of the last 20 bars in the trend direction."
            )
        return "No clear H1 trend. The strategy waits rather than trade a range."
    side = "BUY" if setup["side"] == 1 else "SELL"
    tf = setup["timeframe"]
    state = {
        "ACTIVE": "Setup is active.",
        "TARGET_HIT": "Target reached.",
        "STOPPED": "Stop reached.",
    }[setup["status"]]
    return (
        f"{side} {tf}: trend breakout on a closed {tf} bar, stop 2 x ATR, "
        f"target {TARGET_R:g}R. {state}"
    )


def signal_center_payload(now: datetime | None = None) -> dict[str, Any]:
    """Payload in the shape the Signals page already reads."""
    started = time.monotonic()
    snap = get_trend_signal_feed().snapshot(now)
    setup = snap.get("setup")
    as_of = snap["as_of"]
    direction = "WAIT"
    if isinstance(setup, dict) and setup.get("status") == "ACTIVE":
        direction = "BUY" if setup["side"] == 1 else "SELL"
    item: dict[str, Any] = {
        "symbol": "XAUUSD",
        "canonical_symbol": "XAUUSD",
        "asset_class": "metals",
        "direction": direction,
        "board_status": direction,
        "status": setup["status"] if setup else "WAIT",
        "strategy_id": "trend_following",
        "ai_explanation": _explain(snap),
        "reasoning": _explain(snap),
        "time_generated": setup["signal_time"] if setup else as_of,
        "price": snap.get("last_price"),
        "regime": snap.get("h1_regime"),
        "data_state": "DELAYED" if not snap.get("error") else "UNAVAILABLE",
    }
    if setup:
        digits = 2
        item.update(
            {
                "entry": round(setup["entry"], digits),
                "stop_loss": round(setup["stop_loss"], digits),
                "take_profit": round(setup["take_profit"], digits),
                "rr": TARGET_R,
                "timeframe": setup["timeframe"],
                "signal_type": "MARKET",
            }
        )
    available = snap.get("last_price") is not None
    return {
        "as_of": as_of,
        "source": "trend_strategy",
        "fabricated": False,
        "test_synthetic": False,
        "items": [item] if available else [],
        "universe_size": 1,
        "scanner_status": "ACTIVE" if available else "UNAVAILABLE",
        "latency_ms": int((time.monotonic() - started) * 1000),
        "strategy": "trend_following",
        "data_source": "twelvedata",
        "error": snap.get("error"),
        "dashboard": {
            "total_symbols": 1,
            "enabled_symbols": 1,
            "buy_signals": int(direction == "BUY"),
            "sell_signals": int(direction == "SELL"),
            "wait": int(direction == "WAIT"),
            "scanner_status": "ACTIVE" if available else "UNAVAILABLE",
        },
    }
