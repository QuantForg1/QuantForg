"""Tick-level replay of the 2R core (prepared; needs a tick CSV).

Input: CSV with time,bid,ask (deploy/mt5_gateway/export_ticks.py).
Builds M15/H1 bars from bid ticks, generates signals with the production
engine (``latest_signal`` + ``confirmations_ok``), then fills each trade on
real ticks: buys enter at the first ask after the signal bar closes and exit
at bid; sells the reverse. Stop and 2R target are checked tick by tick, so
spread and intrabar order are real, not assumed. Prints R per trade, PF and
the same summary as the bar harness for a direct comparison.

    python scripts/research/tick_replay.py ticks_xauusd.csv
"""

from __future__ import annotations

import sys
from datetime import timedelta

import pandas as pd

sys.path.insert(0, ".")
from app.domain.institutional_trading.trend_following.engine import (  # noqa: E402
    MIN_BARS,
    Bar,
    confirmations_ok,
    latest_signal,
)


def bars_from_ticks(t: pd.DataFrame, rule: str) -> list[Bar]:
    o = t.set_index("time")["bid"].resample(rule, label="left", closed="left").ohlc().dropna()
    return [
        Bar(open_time=ts.to_pydatetime(), open=r.open, high=r.high, low=r.low, close=r.close)
        for ts, r in o.iterrows()
    ]


def main(path: str) -> None:
    t = pd.read_csv(path, parse_dates=["time"]).sort_values("time").reset_index(drop=True)
    m15 = bars_from_ticks(t, "15min")
    h1 = bars_from_ticks(t, "1h")
    times = t["time"]
    bid = t["bid"].to_numpy()
    ask = t["ask"].to_numpy()
    out = []
    busy_until = None
    for i in range(MIN_BARS, len(m15)):
        close_time = m15[i].open_time + timedelta(minutes=15)
        if busy_until is not None and close_time < busy_until:
            continue
        hist = m15[: i + 1]
        sig = latest_signal(hist, timeframe="M15")
        if sig is None or sig.signal_bar_time != m15[i].open_time:
            continue
        h1_hist = [b for b in h1 if b.open_time + timedelta(hours=1) <= close_time]
        if not confirmations_ok(sig, h1_bars=h1_hist):
            continue
        k = int(times.searchsorted(pd.Timestamp(close_time)))
        if k >= len(times):
            break
        entry = ask[k] if sig.side == 1 else bid[k]
        stop = entry - sig.side * sig.stop_distance
        target = entry + sig.side * sig.stop_distance * sig.target_r
        r = None
        for j in range(k + 1, len(times)):
            px = bid[j] if sig.side == 1 else ask[j]
            if (sig.side == 1 and px <= stop) or (sig.side == -1 and px >= stop):
                r = (px - entry) * sig.side / sig.stop_distance
                break
            if (sig.side == 1 and px >= target) or (sig.side == -1 and px <= target):
                r = (px - entry) * sig.side / sig.stop_distance
                break
        if r is None:
            break
        busy_until = times.iat[j].to_pydatetime()
        out.append({"time": close_time, "side": sig.side, "r": r, "spread": ask[k] - bid[k]})
    df = pd.DataFrame(out)
    if df.empty:
        print("no trades")
        return
    w, lo = df.r[df.r > 0].sum(), -df.r[df.r < 0].sum()
    print(
        f"ticks {len(t):,}  trades {len(df)}  win {100 * (df.r > 0).mean():.1f}%  "
        f"avgR {df.r.mean():+.3f}  PF {w / lo if lo else float('nan'):.2f}  "
        f"totR {df.r.sum():+.1f}  median entry spread {df.spread.median():.3f}"
    )
    df.to_csv("tick_replay_trades.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
