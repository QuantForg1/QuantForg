"""The public Signal board: current gold signal, its live state and a track record.

Built from the same closed-bar trend rules as the live robot (trend_signal_feed):
H1 breakouts, and M15 breakouts that agree with H1 and pass the quality filter.
Every signal is entered at the open of the bar after the signal bar (market
order), so a signal is RUNNING from the moment it is published until price
reaches its stop (LOSS) or its 2R target (WIN). Results are measured in pips
(gold: 1 pip = $0.10) and in R (multiples of the risk at the stop).

Reference prices come from the platform's market data, not a broker fill, so
the board states that results are indicative and excludes spread and costs.
Nothing here places, changes or closes an order.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from app.application.services.trend_signal_feed import (
    _TF_MINUTES,
    _quality_on,
    closed_bars,
    get_trend_signal_feed,
)
from app.domain.institutional_trading.trend_following.engine import (
    BREAKOUT_BARS,
    EMA_FAST,
    EMA_SLOW,
    MIN_BARS,
    STOP_ATR,
    TARGET_R,
    Bar,
    higher_timeframe_agrees,
    m15_quality_ok,
    regime,
    signal_at,
)

PIP = 0.10  # XAUUSD: 1 pip = $0.10
HISTORY_DAYS = {"H1": 14, "M15": 3}
MAX_HISTORY = 40


def _pips(diff: float) -> float:
    return round(diff / PIP, 1)


def _walk(
    sig_side: int, entry: float, stop: float, target: float, later: Sequence[Bar]
) -> tuple[str, float | None, datetime | None, float]:
    """(status, exit_price, exit_time, best_favourable) over later bars."""
    best = 0.0
    for b in later:
        fav = (b.high - entry) if sig_side == 1 else (entry - b.low)
        hit_stop = b.low <= stop if sig_side == 1 else b.high >= stop
        hit_target = b.high >= target if sig_side == 1 else b.low <= target
        if hit_stop:  # stop first when both touch in one bar (conservative)
            return "LOSS", stop, b.open_time, max(best, 0.0)
        best = max(best, fav)
        if hit_target:
            return "WIN", target, b.open_time, best
    return "RUNNING", None, None, best


def build_signals(
    m15: Sequence[Bar], h1: Sequence[Bar], now: datetime
) -> list[dict[str, Any]]:
    """All published signals in the history window, newest first."""
    m15c = closed_bars(m15, "M15", now)
    h1c = closed_bars(h1, "H1", now)
    out: list[dict[str, Any]] = []
    quality = _quality_on()
    for tf, bars in (("H1", h1c), ("M15", m15c)):
        if len(bars) < MIN_BARS + 1:
            continue
        span = timedelta(minutes=_TF_MINUTES[tf])
        since = now - timedelta(days=HISTORY_DAYS[tf])
        cache: dict[str, list[float]] = {}
        for i in range(MIN_BARS - 1, len(bars)):
            close_t = bars[i].open_time + span
            if close_t < since:
                continue
            sig = signal_at(bars, i, timeframe=tf, _cache=cache)
            if sig is None:
                continue
            if tf == "M15":
                htf = [b for b in h1c if b.open_time + timedelta(hours=1) <= close_t]
                if not higher_timeframe_agrees(sig, htf):
                    continue
                if (
                    quality
                    and not m15_quality_ok(sig, m15_bars=bars[: i + 1], h1_bars=htf)[0]
                ):
                    continue
            window = bars[i - BREAKOUT_BARS : i]
            level = (
                max(b.high for b in window)
                if sig.side == 1
                else min(b.low for b in window)
            )
            entry = bars[i + 1].open if i + 1 < len(bars) else bars[i].close
            stop = entry - sig.side * sig.stop_distance
            target = entry + sig.side * sig.stop_distance * TARGET_R
            status, exit_px, exit_t, best = _walk(
                sig.side, entry, stop, target, bars[i + 1 :]
            )
            out.append(
                {
                    "id": f"{tf}-{close_t:%Y%m%d%H%M}-{'B' if sig.side == 1 else 'S'}",
                    "timeframe": tf,
                    "side": "BUY" if sig.side == 1 else "SELL",
                    "published_at": close_t.isoformat(),
                    "entry": round(entry, 2),
                    "stop_loss": round(stop, 2),
                    "take_profit": round(target, 2),
                    "risk_pips": _pips(sig.stop_distance),
                    "target_pips": _pips(sig.stop_distance * TARGET_R),
                    "status": status,
                    "exit_price": round(exit_px, 2) if exit_px is not None else None,
                    "closed_at": exit_t.isoformat() if exit_t else None,
                    "result_pips": (
                        _pips((exit_px - entry) * sig.side)
                        if exit_px is not None
                        else None
                    ),
                    "result_r": (
                        round((exit_px - entry) * sig.side / sig.stop_distance, 2)
                        if exit_px is not None
                        else None
                    ),
                    "max_favourable_pips": _pips(best),
                    "breakout_level": round(level, 2),
                    "signal_close": round(bars[i].close, 2),
                    "atr": round(sig.atr, 2),
                    "confirmed_by_h1": tf == "M15",
                    "quality_filter": tf == "M15" and quality,
                }
            )
    out.sort(key=lambda s: s["published_at"], reverse=True)
    return out[:MAX_HISTORY]


def reasons(sig: dict[str, Any], trend: str) -> list[dict[str, str]]:
    """Plain-language reasons for one signal, from the rule that produced it."""
    buy = sig["side"] == "BUY"
    tf = sig["timeframe"]
    word = "up" if buy else "down"
    out = [
        {
            "title": f"Gold is in a {tf} {word}-trend",
            "detail": (
                f"The {EMA_FAST}-bar average is {'above' if buy else 'below'} the "
                f"{EMA_SLOW}-bar average on {tf}, so the strategy only looks for "
                f"{'buys' if buy else 'sells'}."
            ),
        },
        {
            "title": (
                f"Closed {'above' if buy else 'below'} the {BREAKOUT_BARS}-bar "
                f"{'high' if buy else 'low'}"
            ),
            "detail": (
                f"The {tf} bar closed at {sig['signal_close']:.2f}, beyond the "
                f"{BREAKOUT_BARS}-bar {'high' if buy else 'low'} of "
                f"{sig['breakout_level']:.2f}. A breakout on a closed bar, not a wick."
            ),
        },
    ]
    if sig.get("confirmed_by_h1"):
        out.append(
            {
                "title": "Confirmed by the H1 trend",
                "detail": (
                    "M15 signals are taken only when the hourly trend points the "
                    "same way"
                    + (
                        " and the M15 quality filter (trend strength and room to "
                        "move) passes."
                        if sig.get("quality_filter")
                        else "."
                    )
                ),
            }
        )
    elif trend in {"UP", "DOWN"}:
        out.append(
            {
                "title": f"H1 trend: {trend.lower()}",
                "detail": "The hourly trend is the main filter for every signal.",
            }
        )
    out.append(
        {
            "title": "Stop sized to volatility",
            "detail": (
                f"Stop = {STOP_ATR:g} x ATR ({sig['atr']:.2f}) = "
                f"{sig['risk_pips']:.0f} pips from entry, outside normal noise. "
                f"Target = {TARGET_R:g} x the risk ({sig['target_pips']:.0f} pips)."
            ),
        }
    )
    return out


def _live(sig: dict[str, Any], price: float | None) -> dict[str, Any]:
    if sig["status"] != "RUNNING" or price is None:
        return sig
    side = 1 if sig["side"] == "BUY" else -1
    move = (price - sig["entry"]) * side
    risk = abs(sig["entry"] - sig["stop_loss"]) or 1e-9
    total = abs(sig["take_profit"] - sig["entry"]) or 1e-9
    return {
        **sig,
        "current_price": round(price, 2),
        "floating_pips": _pips(move),
        "floating_r": round(move / risk, 2),
        "progress_to_target": round(max(-1.0, min(1.0, move / total)), 3),
    }


def _stats(signals: Sequence[dict[str, Any]]) -> dict[str, Any]:
    closed = [s for s in signals if s["status"] in {"WIN", "LOSS"}]
    wins = [s for s in closed if s["status"] == "WIN"]
    gross_win = sum(s["result_pips"] for s in wins)
    gross_loss = -sum(s["result_pips"] for s in closed if s["status"] == "LOSS")
    return {
        "signals": len(signals),
        "closed": len(closed),
        "running": sum(1 for s in signals if s["status"] == "RUNNING"),
        "wins": len(wins),
        "losses": len(closed) - len(wins),
        "win_rate": round(len(wins) / len(closed) * 100, 1) if closed else None,
        "net_pips": round(sum(s["result_pips"] for s in closed), 1),
        "net_r": round(sum(s["result_r"] for s in closed), 2),
        "profit_factor": round(gross_win / gross_loss, 2) if gross_loss > 0 else None,
    }


def board_from_bars(
    m15: Sequence[Bar], h1: Sequence[Bar], now: datetime, last_price: float | None
) -> dict[str, Any]:
    signals = [_live(s, last_price) for s in build_signals(m15, h1, now)]
    running = [s for s in signals if s["status"] == "RUNNING"]
    h1c = closed_bars(h1, "H1", now)
    trend = regime(h1c) if len(h1c) >= MIN_BARS else "NONE"
    current = running[0] if running else None
    if current is not None:
        current = {**current, "reasons": reasons(current, trend)}
    return {
        "symbol": "XAUUSD",
        "as_of": now.replace(microsecond=0).isoformat(),
        "price": round(last_price, 2) if last_price is not None else None,
        "h1_trend": trend,
        "current": current,
        "running": running,
        "history": signals,
        "stats": _stats(signals),
        "pip_size": PIP,
        "target_r": TARGET_R,
        "method": (
            "Gold trend strategy on closed bars: H1 breakouts, and M15 breakouts "
            "that agree with H1. Stop 2 x ATR, target 2R. Entered at the next "
            "bar's open."
        ),
        "disclaimer": (
            "Results use market reference prices and exclude spread, commission "
            "and slippage. Past results do not guarantee future results. "
            "Education, not financial advice."
        ),
    }


def signal_board(now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    feed = get_trend_signal_feed()
    snap = feed.snapshot(now)
    m15, h1 = feed.bars()
    board = board_from_bars(m15, h1, now, snap.get("last_price"))
    board["data_ok"] = not snap.get("error") and snap.get("last_price") is not None
    return board


_CACHE: dict[str, Any] = {}
_CACHE_SECONDS = 20.0


def cached_signal_board() -> dict[str, Any]:
    """signal_board() reused for a few seconds across requests."""
    import time

    hit = _CACHE.get("board")
    if hit and time.monotonic() - hit[0] < _CACHE_SECONDS:
        cached: dict[str, Any] = hit[1]
        return cached
    board = signal_board()
    _CACHE["board"] = (time.monotonic(), board)
    return board
