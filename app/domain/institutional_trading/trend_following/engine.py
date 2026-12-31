"""Trend-following strategy (QuantForg 2.0) — pure, deterministic rules.

Rules (fixed before the 2026-12-18 study, see docs/production/QUANTFORG_2_0.md):

* Regime: EMA(50) above EMA(200) is an up-trend, below is a down-trend; on
  H1 the two must be at least 1 x ATR apart (trend-strength filter).
* Entry signal on a CLOSED bar: in an up-trend the close breaks above the
  highest high of the previous 20 bars (long); in a down-trend the close breaks
  below the lowest low of the previous 20 bars (short).
* Fill: the open of the next bar (buy at ask = bid + spread) plus slippage.
* Stop: 2 x ATR(14, Wilder) of the signal timeframe. Target: 2R.
* Exits are checked on later closed bars; a bar that touches both levels is a
  stop (conservative). An optional time stop closes at the bar close.

Bars are bid prices. Nothing here places orders.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

EMA_FAST = 50
EMA_SLOW = 200
BREAKOUT_BARS = 20
ATR_PERIOD = 14
STOP_ATR = 2.0
TARGET_R = 2.0
SLIPPAGE = 0.10
MIN_BARS = EMA_SLOW + 10
# Trend-strength filter: |EMA50 - EMA200| must be at least this many ATRs.
# 2026-12-18 follow-up study: on H1 it lifted PF 1.60 -> 1.77 and R/trade
# +0.24 -> +0.30 with lower drawdown; on M15 it was mixed, so M15 keeps 0.
MIN_TREND_SEPARATION_ATR: dict[str, float] = {
    "H1": 1.0,
    "M30": 0.0,
    "M15": 0.0,
    "M5": 0.0,
}
# Time stop in bars per timeframe (None = no time stop).
TIME_STOP_BARS: dict[str, int | None] = {"M5": 288, "M15": 96, "M30": 48, "H1": None}


@dataclass(frozen=True, slots=True)
class Bar:
    open_time: datetime
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True, slots=True)
class TrendSignal:
    timeframe: str
    side: int  # +1 long, -1 short
    signal_bar_time: datetime
    stop_distance: float
    target_r: float
    regime: str
    atr: float


@dataclass(frozen=True, slots=True)
class PaperFill:
    entry_time: datetime
    entry: float
    stop: float
    target: float
    risk_per_unit: float  # loss per ounce at the stop, costs included


@dataclass(frozen=True, slots=True)
class PaperExit:
    exit_time: datetime
    exit: float
    reason: str  # STOP | TARGET | TIME
    r_multiple: float
    pnl_per_unit: float


def ema(values: Sequence[float], span: int) -> list[float]:
    """Exponential moving average, seeded with the first value (adjust=False)."""
    if not values:
        return []
    alpha = 2.0 / (span + 1.0)
    out = [float(values[0])]
    for v in values[1:]:
        out.append(alpha * float(v) + (1.0 - alpha) * out[-1])
    return out


def atr(bars: Sequence[Bar], period: int = ATR_PERIOD) -> list[float]:
    """Wilder ATR (EWM with alpha 1/period), first true range = high - low."""
    if not bars:
        return []
    alpha = 1.0 / period
    trs: list[float] = []
    prev_close: float | None = None
    for b in bars:
        if prev_close is None:
            tr = b.high - b.low
        else:
            tr = max(b.high - b.low, abs(b.high - prev_close), abs(b.low - prev_close))
        trs.append(tr)
        prev_close = b.close
    out = [trs[0]]
    for tr in trs[1:]:
        out.append(alpha * tr + (1.0 - alpha) * out[-1])
    return out


def regime(bars: Sequence[Bar]) -> str:
    """UP / DOWN / NONE from EMA50 vs EMA200 on the last closed bar."""
    if len(bars) < MIN_BARS:
        return "NONE"
    closes = [b.close for b in bars]
    fast, slow = ema(closes, EMA_FAST)[-1], ema(closes, EMA_SLOW)[-1]
    if fast > slow:
        return "UP"
    if fast < slow:
        return "DOWN"
    return "NONE"


def signal_at(
    bars: Sequence[Bar],
    index: int,
    *,
    timeframe: str,
    _cache: dict[str, list[float]] | None = None,
) -> TrendSignal | None:
    """Signal on closed bar ``index`` (needs MIN_BARS of history), else None."""
    if index < MIN_BARS - 1 or index >= len(bars):
        return None
    cache: dict[str, list[float]] = _cache if _cache is not None else {}
    if "fast" not in cache:
        closes = [b.close for b in bars]
        cache["fast"] = ema(closes, EMA_FAST)
        cache["slow"] = ema(closes, EMA_SLOW)
        cache["atr"] = atr(bars)
    fast, slow, a = cache["fast"][index], cache["slow"][index], cache["atr"][index]
    if a <= 0:
        return None
    window = bars[index - BREAKOUT_BARS : index]
    hi = max(b.high for b in window)
    lo = min(b.low for b in window)
    close = bars[index].close
    stop = STOP_ATR * a
    if abs(fast - slow) < MIN_TREND_SEPARATION_ATR.get(timeframe, 0.0) * a:
        return None
    if fast > slow and close > hi:
        return TrendSignal(timeframe, 1, bars[index].open_time, stop, TARGET_R, "UP", a)
    if fast < slow and close < lo:
        return TrendSignal(
            timeframe, -1, bars[index].open_time, stop, TARGET_R, "DOWN", a
        )
    return None


def higher_timeframe_agrees(signal: TrendSignal, htf_bars: Sequence[Bar]) -> bool:
    """M15 confirmation: the closed-H1 regime must point the same way.

    2026-12-18 study: PF 1.14 -> 1.23, R/trade +0.10 -> +0.16 and max drawdown
    34.5% -> 26.7% on M15. Not applied to H1 signals.
    """
    if signal.timeframe != "M15":
        return True
    htf = regime(htf_bars)
    return (htf == "UP" and signal.side == 1) or (htf == "DOWN" and signal.side == -1)


def strong_trend(bars: Sequence[Bar], *, min_atr: float = 1.0) -> bool:
    """|EMA50 - EMA200| >= min_atr x ATR on the last closed bar."""
    if len(bars) < MIN_BARS:
        return False
    closes = [b.close for b in bars]
    gap = abs(ema(closes, EMA_FAST)[-1] - ema(closes, EMA_SLOW)[-1])
    return gap >= min_atr * atr(bars)[-1]


def confirmations_ok(
    signal: TrendSignal,
    *,
    h1_bars: Sequence[Bar],
    m15_bars: Sequence[Bar] | None = None,
) -> bool:
    """Higher-timeframe confirmation per signal timeframe.

    * H1: none (its own trend-strength filter is in signal_at).
    * M15: the closed-H1 regime agrees.
    * M5 (optional, off by default): H1 regime agrees AND is strong, and the
      closed-M15 regime agrees. 2026-12-22 study (7 weeks of M5 data only):
      PF 0.98 -> 1.10 with these filters; too little data to call it an edge.
    """
    if signal.timeframe == "M15":
        return higher_timeframe_agrees(signal, h1_bars)
    if signal.timeframe == "M5":
        if not strong_trend(h1_bars):
            return False
        h1_ok = regime(h1_bars) == ("UP" if signal.side == 1 else "DOWN")
        m15_ok = regime(m15_bars or []) == ("UP" if signal.side == 1 else "DOWN")
        return h1_ok and m15_ok
    return True


# M15 quality filter (2026-12-30 study, scripts/research/exp5_exp6_m15_quality.py):
# the H4 EMA50/200 trend must agree, and the close must break at least two of
# the 20/40/55-bar channels. M15, 2024-11..2026-11, costs included, 1% risk:
# design year PF 1.28 -> 1.47, max DD 27.2% -> 18.8%; test year PF 1.26 -> 1.50,
# max DD 24.0% -> 13.1%; spread x2 + 1-bar delay test PF 1.18 -> 1.40.
# Fewer trades (about 37 a month instead of 58).
VOTE_CHANNELS = (20, 40, 55)
VOTE_NEEDED = 2
H4_HOURS = 4
H4_MIN_BARS = EMA_SLOW + 10
# EMA200 on H4 needs a long run-in to match a full-history EMA: 600 H4 bars.
H1_BARS_FOR_H4 = 2400


def channel_vote(bars: Sequence[Bar], index: int, side: int) -> bool:
    """Close of ``bars[index]`` beyond at least 2 of the 20/40/55-bar channels."""
    if index < max(VOTE_CHANNELS):
        return False
    close = bars[index].close
    votes = 0
    for n in VOTE_CHANNELS:
        window = bars[index - n : index]
        broke = (
            close > max(b.high for b in window)
            if side == 1
            else close < min(b.low for b in window)
        )
        votes += int(broke)
    return votes >= VOTE_NEEDED


def h4_bars_from_h1(h1_bars: Sequence[Bar]) -> list[Bar]:
    """Completed H4 bars (00/04/08/12/16/20 UTC) built from closed H1 bars.

    A 4-hour block counts once its end has passed the end of the last closed
    H1 bar; a block with missing hours (market break) still counts then.
    """
    if not h1_bars:
        return []
    from datetime import timedelta

    last_end = h1_bars[-1].open_time + timedelta(hours=1)
    blocks: dict[datetime, list[Bar]] = {}
    for b in h1_bars:
        start = b.open_time.replace(
            hour=b.open_time.hour - b.open_time.hour % H4_HOURS,
            minute=0,
            second=0,
            microsecond=0,
        )
        blocks.setdefault(start, []).append(b)
    out = []
    for start in sorted(blocks):
        if start + timedelta(hours=H4_HOURS) > last_end:
            continue
        g = blocks[start]
        out.append(
            Bar(
                start,
                g[0].open,
                max(x.high for x in g),
                min(x.low for x in g),
                g[-1].close,
            )
        )
    return out


def h4_trend_ok(signal: TrendSignal, *, h1_bars: Sequence[Bar]) -> tuple[bool, str]:
    """(ok, reason): the H4 EMA50/200 trend points the same way.

    The M30 filter. 31 Dec 2026 study (M30_AND_SMALL_ACCOUNT_2026_12_31.md),
    H1 + M15 with M30 added: 28 -> 31 trades a month, 2025 +110R -> +106R, 2026
    +67R -> +98R, max drawdown 24R -> 21R. Fails closed on short history.
    """
    h4 = h4_bars_from_h1(h1_bars)
    if len(h4) < H4_MIN_BARS:
        return False, "H4_HISTORY_SHORT"
    if regime(h4) != ("UP" if signal.side == 1 else "DOWN"):
        return False, "H4_TREND_DISAGREES"
    return True, ""


def m15_quality_ok(
    signal: TrendSignal, *, m15_bars: Sequence[Bar], h1_bars: Sequence[Bar]
) -> tuple[bool, str]:
    """(ok, reason). Fails closed when the H4 history is too short."""
    ok, why = h4_trend_ok(signal, h1_bars=h1_bars)
    if not ok:
        return False, why
    if not channel_vote(m15_bars, len(m15_bars) - 1, signal.side):
        return False, "CHANNEL_VOTE_FAILED"
    return True, ""


def latest_signal(bars: Sequence[Bar], *, timeframe: str) -> TrendSignal | None:
    """Signal on the last closed bar of ``bars`` (all bars must be closed)."""
    return signal_at(bars, len(bars) - 1, timeframe=timeframe)


def fill(signal: TrendSignal, next_bar: Bar, *, spread: float) -> PaperFill:
    """Paper fill at the next bar's open, costs included."""
    side = signal.side
    entry = next_bar.open + (spread if side == 1 else 0.0) + side * SLIPPAGE
    stop = entry - side * signal.stop_distance
    target = entry + side * signal.stop_distance * signal.target_r
    risk = signal.stop_distance + spread + 2 * SLIPPAGE
    return PaperFill(next_bar.open_time, entry, stop, target, risk)


def check_exit(
    side: int,
    position: PaperFill,
    bar: Bar,
    *,
    spread: float,
    bars_held: int,
    time_stop_bars: int | None,
) -> PaperExit | None:
    """Exit on ``bar`` if the stop, target or time stop is reached."""
    if side == 1:
        hit_stop = bar.low <= position.stop
        hit_target = bar.high >= position.target
    else:  # a short closes at the ask
        hit_stop = bar.high + spread >= position.stop
        hit_target = bar.low + spread <= position.target
    if hit_stop:
        px, reason = position.stop - side * SLIPPAGE, "STOP"
    elif hit_target:
        px, reason = position.target - side * SLIPPAGE, "TARGET"
    elif time_stop_bars is not None and bars_held >= time_stop_bars:
        close_px = bar.close if side == 1 else bar.close + spread
        px, reason = close_px - side * SLIPPAGE, "TIME"
    else:
        return None
    pnl = (px - position.entry) * side
    return PaperExit(bar.open_time, px, reason, pnl / position.risk_per_unit, pnl)


def min_lot_loss_usd(signal: TrendSignal, *, spread: float, ounces: float) -> float:
    """Dollar loss at the stop for ``ounces`` (0.01 lot of XAUUSD = 1 oz)."""
    return (signal.stop_distance + spread + 2 * SLIPPAGE) * ounces


def timeframe_for_equity(
    equity: float, *, h1_min_lot_loss: float, risk_pct: float
) -> str:
    """H1 when 1 x min lot fits the per-trade budget at H1 stops, else M15."""
    budget = equity * risk_pct / 100.0
    return "H1" if h1_min_lot_loss > 0 and budget >= h1_min_lot_loss else "M15"
