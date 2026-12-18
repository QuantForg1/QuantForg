"""Pre-registered XAUUSD strategy study for QuantForg 2.0.

No parameter optimisation: every rule below is fixed before looking at results,
so period-by-period results are honest out-of-sample checks.
Costs: real spread per bar (points * 0.001) + 0.10 USD slippage per side.
Account model: $1,000 start, 1% risk/trade, 2% aggregate, 3% daily halt,
max 2 positions, 0.01 min lot (1 oz => $1 per $1 move), trade skipped when
the min lot would risk more than the budget. Same-bar SL+TP => SL.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
import pandas as pd

SLIP = 0.10
OZ_PER_LOT = 100.0


def load(path: str) -> pd.DataFrame:
    d = pd.read_csv(path, parse_dates=["time"])
    d["spread_px"] = d["spread"] * 0.001
    return d.reset_index(drop=True)


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def atr(d: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def rsi(s: pd.Series, n: int = 14) -> pd.Series:
    diff = s.diff()
    up = diff.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-diff.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


# ---------------------------------------------------------------- signals
# Each returns a list of (bar_index_of_signal, side, stop_distance, target_R)


def sig_trend_h1(h: pd.DataFrame):
    e50, e200, a = ema(h.close, 50), ema(h.close, 200), atr(h)
    hi20, lo20 = h.high.rolling(20).max().shift(), h.low.rolling(20).min().shift()
    out = []
    for i in range(210, len(h) - 1):
        if e50[i] > e200[i] and h.close[i] > hi20[i]:
            out.append((i, 1, 2.0 * a[i], 2.0))
        elif e50[i] < e200[i] and h.close[i] < lo20[i]:
            out.append((i, -1, 2.0 * a[i], 2.0))
    return out


def sig_london_breakout_m15(m: pd.DataFrame):
    """Asia range 00:00-07:00 UTC; first M15 close outside it 07:00-11:00."""
    a = atr(m)
    out, day, rng, done = [], None, None, False
    hrs = m.time.dt.hour
    for i in range(20, len(m) - 1):
        t = m.time[i]
        if t.date() != day:
            day, done = t.date(), False
            mask = (m.time.dt.date == day) & (hrs < 7)
        if hrs[i] < 7 or done or hrs[i] >= 11:
            continue
        if rng is None or rng[0] != day:
            asia = m.loc[(m.time.dt.date == day) & (hrs < 7)]
            if len(asia) < 20:
                done = True
                continue
            rng = (day, asia.high.max(), asia.low.min())
        _, top, bot = rng
        width = top - bot
        if width <= 0 or width > 3 * a[i]:
            done = True
            continue
        if m.close[i] > top:
            out.append((i, 1, min(width, 1.5 * a[i]) + 0.0, 2.0)); done = True
        elif m.close[i] < bot:
            out.append((i, -1, min(width, 1.5 * a[i]), 2.0)); done = True
    return out


def sig_pullback_m15(m: pd.DataFrame, h: pd.DataFrame):
    """H1 trend (EMA50 vs EMA200) + M15 pullback to EMA20 with RSI recovery."""
    h = h.copy()
    h["up"] = ema(h.close, 50) > ema(h.close, 200)
    h["dn"] = ema(h.close, 50) < ema(h.close, 200)
    # H1 bar closes 1h after its open time: use it only from then on (no lookahead)
    h["avail"] = h.time + pd.Timedelta(hours=1)
    mm = pd.merge_asof(m[["time"]], h[["avail", "up", "dn"]], left_on="time", right_on="avail")
    e20, r, a = ema(m.close, 20), rsi(m.close), atr(m)
    out = []
    for i in range(50, len(m) - 1):
        if mm.up[i] is True and m.low[i] <= e20[i] and r[i - 1] < 45 <= r[i] and m.close[i] > e20[i]:
            out.append((i, 1, 1.5 * a[i], 2.0))
        elif mm.dn[i] is True and m.high[i] >= e20[i] and r[i - 1] > 55 >= r[i] and m.close[i] < e20[i]:
            out.append((i, -1, 1.5 * a[i], 2.0))
    return out


def sig_m1_scalp_like(m1: pd.DataFrame):
    """Rough proxy of the current live robot: M1, stop 1.0 x ATR, target 1.5R."""
    e9, e21, a = ema(m1.close, 9), ema(m1.close, 21), atr(m1)
    out = []
    for i in range(30, len(m1) - 1):
        if e9[i - 1] <= e21[i - 1] and e9[i] > e21[i]:
            out.append((i, 1, 1.0 * a[i], 1.5))
        elif e9[i - 1] >= e21[i - 1] and e9[i] < e21[i]:
            out.append((i, -1, 1.0 * a[i], 1.5))
    return out


# ---------------------------------------------------------------- engine


def simulate(d: pd.DataFrame, signals, *, start_eq=1000.0, risk_pct=1.0, agg_pct=2.0,
             daily_pct=3.0, max_pos=2, min_lot=0.01, lot_step=0.01, max_hold=None):
    sigs = {}
    for s in signals:
        sigs.setdefault(s[0], []).append(s)
    eq = start_eq
    open_pos = []  # dicts
    trades = []
    skipped_minlot = skipped_halt = skipped_cap = 0
    day, day_start_eq, halted = None, eq, False
    O, H, L, C, SP, T = (d[c].to_numpy() for c in ("open", "high", "low", "close", "spread_px", "time"))
    for i in range(len(d)):
        t = pd.Timestamp(T[i])
        if t.date() != day:
            day, day_start_eq, halted = t.date(), eq, False
        # manage open positions on bar i
        still = []
        for p in open_pos:
            if i <= p["entry_i"]:
                still.append(p); continue
            hit_sl = (L[i] <= p["sl"]) if p["side"] == 1 else (H[i] + SP[i] >= p["sl"])
            hit_tp = (H[i] >= p["tp"]) if p["side"] == 1 else (L[i] + SP[i] <= p["tp"])
            exit_px = None
            if hit_sl:
                exit_px = p["sl"] - p["side"] * SLIP
            elif hit_tp:
                exit_px = p["tp"] - p["side"] * SLIP
            elif max_hold and i - p["entry_i"] >= max_hold:
                exit_px = C[i] - (SP[i] if p["side"] == 1 else 0) * 0 - p["side"] * SLIP
            if exit_px is None:
                still.append(p); continue
            pnl = (exit_px - p["entry"]) * p["side"] * p["lots"] * OZ_PER_LOT
            eq += pnl
            trades.append({"time": p["time"], "exit_time": t, "side": p["side"], "pnl": pnl,
                           "r": pnl / p["risk_usd"], "lots": p["lots"]})
        open_pos = still
        if day_start_eq - eq >= day_start_eq * daily_pct / 100:
            halted = True
        # new entries from signals on bar i-1, filled at open of bar i
        for (si, side, stop, tr) in sigs.get(i - 1, []):
            if halted:
                skipped_halt += 1; continue
            if len(open_pos) >= max_pos or stop <= 0 or not math.isfinite(stop):
                skipped_cap += 1; continue
            entry = O[i] + (SP[i] if side == 1 else 0) + side * SLIP  # buy at ask
            budget = eq * risk_pct / 100
            open_risk = sum(p["risk_usd"] for p in open_pos)
            budget = min(budget, eq * agg_pct / 100 - open_risk)
            per_lot = (stop + SP[i] + 2 * SLIP) * OZ_PER_LOT  # loss at SL incl. costs
            lots = math.floor(budget / per_lot / lot_step + 1e-9) * lot_step
            if lots < min_lot:
                skipped_minlot += 1; continue
            sl = entry - side * stop
            tp = entry + side * stop * tr
            open_pos.append({"entry_i": i, "side": side, "entry": entry, "sl": sl, "tp": tp,
                             "lots": lots, "risk_usd": lots * per_lot, "time": t})
    tr = pd.DataFrame(trades)
    return tr, eq, {"skipped_minlot": skipped_minlot, "skipped_halt": skipped_halt,
                    "skipped_cap": skipped_cap}


def stats(tr: pd.DataFrame, start=1000.0):
    if tr.empty:
        return {"trades": 0}
    wins, losses = tr.pnl[tr.pnl > 0].sum(), -tr.pnl[tr.pnl < 0].sum()
    curve = start + tr.pnl.cumsum()
    peak = np.maximum.accumulate(np.concatenate([[start], curve.to_numpy()]))[1:]
    dd = ((peak - curve) / peak).max()
    return {"trades": int(len(tr)), "win_pct": round(100 * (tr.pnl > 0).mean(), 1),
            "pf": round(wins / losses, 2) if losses else None,
            "exp_r": round(tr.r.mean(), 3), "net_usd": round(tr.pnl.sum(), 2),
            "max_dd_pct": round(100 * dd, 1)}


def by_half_year(tr: pd.DataFrame):
    if tr.empty:
        return {}
    k = tr.time.dt.year.astype(str) + "H" + ((tr.time.dt.month > 6) + 1).astype(str)
    return {p: stats(g) for p, g in tr.groupby(k)}


def monte_carlo(tr: pd.DataFrame, n=5000, horizon=200, start=1000.0, seed=7):
    """Bootstrap R-multiples at 1% risk: chance of -20% / -50% and median end."""
    rng = np.random.default_rng(seed)
    r = tr.r.to_numpy()
    ends, dd20, dd50 = [], 0, 0
    for _ in range(n):
        seq = rng.choice(r, size=horizon, replace=True)
        eq, peak, worst = start, start, 0.0
        for x in seq:
            eq += eq * 0.01 * x
            peak = max(peak, eq)
            worst = max(worst, (peak - eq) / peak)
        ends.append(eq)
        dd20 += worst >= 0.20
        dd50 += worst >= 0.50
    ends = np.array(ends)
    return {"median_end": round(float(np.median(ends)), 0), "p10_end": round(float(np.percentile(ends, 10)), 0),
            "p90_end": round(float(np.percentile(ends, 90)), 0), "p_loss": round(float((ends < start).mean()), 3),
            "p_dd20": round(dd20 / n, 3), "p_dd50": round(dd50 / n, 3)}


if __name__ == "__main__":
    up = "/mnt/user-data/uploads/"
    h1 = load(up + "59d1d199-XAUUSD_H1.csv")
    m15 = load(up + "9087867f-XAUUSD_M15.csv")
    m1 = load(up + "69ce1436-XAUUSD_M1.csv")
    runs = {
        "trend_h1": (h1, sig_trend_h1(h1), {}),
        "london_breakout_m15": (m15, sig_london_breakout_m15(m15), {"max_hold": 32}),
        "pullback_m15": (m15, sig_pullback_m15(m15, h1), {"max_hold": 48}),
        "m1_scalp_proxy": (m1, sig_m1_scalp_like(m1), {"max_hold": 30}),
    }
    res = {}
    for name, (d, s, kw) in runs.items():
        tr, eq, sk = simulate(d, s, **kw)
        # unconstrained R view: same rules but sized as if account were big (no min-lot skips)
        tr_big, _, sk_big = simulate(d, s, start_eq=100000.0, **kw)
        res[name] = {"signals": len(s), "account_1k": stats(tr), "end_equity": round(eq, 2), **sk,
                     "edge_big_account": stats(tr_big, 100000.0), "big_skips": sk_big,
                     "halves": by_half_year(tr_big),
                     "mc_1pct_200": monte_carlo(tr_big) if len(tr_big) > 30 else None}
        tr_big.assign(strategy=name).to_csv(f"trades_{name}.csv", index=False)
        print(name, json.dumps(res[name], default=str), file=sys.stderr)
    json.dump(res, open("results.json", "w"), indent=1, default=str)
