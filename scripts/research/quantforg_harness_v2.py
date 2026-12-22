"""QuantForg research harness v2 (2026-12-22).

One shared event simulator for every candidate strategy, so results are
comparable. Rules for each strategy are fixed BEFORE looking at the test year.

Data: XAUUSD M15 + H1 bars (bid), 2024-11-26 .. 2026-11-26, broker spread per bar.
Costs: per-bar spread + $0.10 slippage each side. Commission/swap not modelled.
Split: DESIGN = before 2025-11-26 ; TEST (untouched) = from 2025-11-26.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

UP = "/mnt/user-data/uploads/"
SLIP = 0.10
SPLIT = pd.Timestamp("2025-11-26", tz="UTC")


def load(name):
    d = pd.read_csv(UP + name, parse_dates=["time"])
    d["spread_px"] = d["spread"] * 0.001
    return d.reset_index(drop=True)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def atr(d, n=14):
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def rsi(c, n=14):
    s = pd.Series(c).diff()
    up = s.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-s.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


M15 = load("9087867f-XAUUSD_M15.csv")
H1 = load("59d1d199-XAUUSD_H1.csv")
T = M15.time
O, H, L, C, SP = (M15[c].to_numpy() for c in ("open", "high", "low", "close", "spread_px"))
A = atr(M15)
E20, E50, E200 = ema(C, 20), ema(C, 50), ema(C, 200)
RSI = rsi(C)

# --- H1 context aligned to M15 bars (only CLOSED H1 bars are visible) -------
h = H1.copy()
ha = atr(h)
he50, he200 = ema(h.close.to_numpy(), 50), ema(h.close.to_numpy(), 200)
h["sep"] = (he50 - he200) / ha  # trend strength in ATRs (signed)
h["vol"] = ha / pd.Series(ha).rolling(100).median().to_numpy()
h["avail"] = h.time + pd.Timedelta(hours=1)
ctx = pd.merge_asof(M15[["time"]], h[["avail", "sep", "vol"]], left_on="time", right_on="avail")
HSEP = ctx.sep.to_numpy()
HVOL = ctx.vol.to_numpy()


def regime(i):
    """Pre-registered H1 regime classifier."""
    s, v = HSEP[i], HVOL[i]
    if not np.isfinite(s) or not np.isfinite(v):
        return "UNKNOWN"
    if v >= 2.5:
        return "ABNORMAL"
    if s >= 1.0:
        return "STRONG_UP"
    if s <= -1.0:
        return "STRONG_DOWN"
    if s >= 0.3:
        return "WEAK_UP"
    if s <= -0.3:
        return "WEAK_DOWN"
    return "SIDEWAYS"


REG = np.array([regime(i) for i in range(len(C))])
H_UP = HSEP > 0
H_DN = HSEP < 0


@dataclass
class Sig:
    i: int          # signal bar (closed); fill at open of i+1
    side: int
    stop: float     # price distance
    target_r: float
    strat: str


# ---------------- strategies (rules fixed before testing) -----------------
def s_trend_breakout(n=20):
    hi = pd.Series(H).rolling(n).max().shift().to_numpy()
    lo = pd.Series(L).rolling(n).min().shift().to_numpy()
    out = []
    for i in range(210, len(C) - 1):
        if E50[i] > E200[i] and C[i] > hi[i] and H_UP[i]:
            out.append(Sig(i, 1, 2 * A[i], 2.0, "A_breakout"))
        elif E50[i] < E200[i] and C[i] < lo[i] and H_DN[i]:
            out.append(Sig(i, -1, 2 * A[i], 2.0, "A_breakout"))
    return out


def s_trend_pullback():
    """M15+H1 trend; low tags EMA20 within the last 3 bars; momentum recovery:
    close above previous high (long) with RSI > 50. Stop below the 5-bar swing
    low, clamped to [1.0, 2.5] x ATR. Target 2R."""
    out = []
    for i in range(210, len(C) - 1):
        if E50[i] > E200[i] and H_UP[i]:
            tagged = min(L[i - 2 : i + 1]) <= E20[i]
            if tagged and C[i] > H[i - 1] and C[i] > E20[i] and RSI[i] > 50:
                sw = C[i] - min(L[i - 4 : i + 1])
                out.append(Sig(i, 1, float(np.clip(sw, 1.0 * A[i], 2.5 * A[i])), 2.0, "B_pullback"))
        elif E50[i] < E200[i] and H_DN[i]:
            tagged = max(H[i - 2 : i + 1]) >= E20[i]
            if tagged and C[i] < L[i - 1] and C[i] < E20[i] and RSI[i] < 50:
                sw = max(H[i - 4 : i + 1]) - C[i]
                out.append(Sig(i, -1, float(np.clip(sw, 1.0 * A[i], 2.5 * A[i])), 2.0, "B_pullback"))
    return out


def s_breakout_retest(n=20, window=8):
    """A 20-bar breakout in the trend direction, then within 8 bars a retest
    (low within 0.25 ATR of the broken level) and a close back beyond it.
    Stop 1.5 ATR beyond the level, measured from entry; target 2R."""
    hi = pd.Series(H).rolling(n).max().shift().to_numpy()
    lo = pd.Series(L).rolling(n).min().shift().to_numpy()
    out = []
    pending = []  # (expire_i, side, level)
    for i in range(210, len(C) - 1):
        keep = []
        fired = False
        for exp, side, lvl in pending:
            if i > exp or fired:
                continue
            if side == 1 and L[i] <= lvl + 0.25 * A[i] and C[i] > lvl:
                out.append(Sig(i, 1, max(C[i] - (lvl - 1.5 * A[i]), A[i]), 2.0, "C_retest"))
                fired = True
            elif side == -1 and H[i] >= lvl - 0.25 * A[i] and C[i] < lvl:
                out.append(Sig(i, -1, max((lvl + 1.5 * A[i]) - C[i], A[i]), 2.0, "C_retest"))
                fired = True
            else:
                keep.append((exp, side, lvl))
        pending = [] if fired else keep
        if E50[i] > E200[i] and C[i] > hi[i] and H_UP[i]:
            pending.append((i + window, 1, hi[i]))
        elif E50[i] < E200[i] and C[i] < lo[i] and H_DN[i]:
            pending.append((i + window, -1, lo[i]))
    return out


def s_range():
    """Only in H1 SIDEWAYS regime: Bollinger(20,2) — previous bar closed
    outside the band, this bar closes back inside (reversal confirmation).
    Stop 1.5 ATR beyond the extreme; target 1.5R."""
    mid = pd.Series(C).rolling(20).mean().to_numpy()
    sd = pd.Series(C).rolling(20).std().to_numpy()
    up, dn = mid + 2 * sd, mid - 2 * sd
    out = []
    for i in range(210, len(C) - 1):
        if REG[i] != "SIDEWAYS":
            continue
        if C[i - 1] < dn[i - 1] and C[i] > dn[i]:
            stop = C[i] - (min(L[i - 1], L[i]) - 0.5 * A[i])
            out.append(Sig(i, 1, max(stop, A[i]), 1.5, "D_range"))
        elif C[i - 1] > up[i - 1] and C[i] < up[i]:
            stop = (max(H[i - 1], H[i]) + 0.5 * A[i]) - C[i]
            out.append(Sig(i, -1, max(stop, A[i]), 1.5, "D_range"))
    return out


# ---------------- portfolio simulator with central risk -------------------
@dataclass
class Risk:
    risk_pct: float = 1.0
    agg_pct: float = 2.0
    daily_pct: float = 6.0
    max_pos: int = 2
    streak_pause: tuple | None = None      # (n_losses, hours)
    reduce_after: int | None = None        # halve risk after N losses in a row
    equity_ma: int | None = None           # halve risk below MA of R-curve
    regime_filter: dict | None = None      # strat -> allowed regimes
    delay_bars: int = 0
    spread_mult: float = 1.0
    max_hold: int = 96
    start_eq: float = 1000.0
    min_lot_oz: float = 1.0                # 0.01 lot = 1 oz; None-like 0 = fractional
    floor_min_lot: bool = False            # reduced risk never drops below 1 min lot


def simulate(sigs, rk: Risk, start=None, end=None):
    by_i = {}
    for s in sigs:
        by_i.setdefault(s.i + rk.delay_bars, []).append(s)
    eq = rk.start_eq
    pos = []
    trades = []
    day = None
    day_eq = eq
    halted = False
    streak = 0
    pause_until = None
    rcurve = []
    seen = set()
    for i in range(len(C)):
        t = T[i]
        if start is not None and t < start:
            continue
        if end is not None and t >= end:
            break
        if t.date() != day:
            day, day_eq, halted = t.date(), eq, False
        sp = SP[i] * rk.spread_mult
        still = []
        for p in pos:
            if i <= p["ei"]:
                still.append(p)
                continue
            s = p["side"]
            hit_sl = (L[i] <= p["sl"]) if s == 1 else (H[i] + sp >= p["sl"])
            hit_tp = (H[i] >= p["tp"]) if s == 1 else (L[i] + sp <= p["tp"])
            px = None
            if hit_sl:
                px = p["sl"] - s * SLIP
            elif hit_tp:
                px = p["tp"] - s * SLIP
            elif i - p["ei"] >= rk.max_hold:
                px = (C[i] if s == 1 else C[i] + sp) - s * SLIP
            if px is None:
                still.append(p)
                continue
            pnl = (px - p["entry"]) * s * p["oz"]
            eq += pnl
            r = pnl / p["risk"]
            trades.append((p["t"], p["strat"], r, pnl, REG[p["si"]], p["t"].hour))
            rcurve.append((rcurve[-1] if rcurve else 0) + r)
            streak = streak + 1 if r < 0 else 0
            if rk.streak_pause and streak >= rk.streak_pause[0]:
                pause_until = t + pd.Timedelta(hours=rk.streak_pause[1])
                streak = 0
        pos = still
        if day_eq - eq >= day_eq * rk.daily_pct / 100:
            halted = True
        for s in by_i.get(i - 1, []):
            key = (s.i, s.side)
            if key in seen:            # duplicate signal across strategies
                continue
            if halted or len(pos) >= rk.max_pos:
                continue
            if pause_until is not None and t < pause_until:
                continue
            if rk.regime_filter and REG[s.i] not in rk.regime_filter.get(s.strat, set()):
                continue
            if any(p["side"] == -s.side for p in pos):
                continue
            pct = rk.risk_pct
            full_budget = min(eq * rk.risk_pct / 100, eq * rk.agg_pct / 100 - sum(p["risk"] for p in pos))
            if rk.reduce_after and streak >= rk.reduce_after:
                pct /= 2
            if rk.equity_ma and len(rcurve) >= rk.equity_ma:
                w = [x for x in rcurve[-rk.equity_ma:]]
                if rcurve[-1] < sum(w) / len(w):
                    pct /= 2
            open_risk = sum(p["risk"] for p in pos)
            budget = min(eq * pct / 100, eq * rk.agg_pct / 100 - open_risk)
            per_oz = s.stop + sp + 2 * SLIP
            if rk.min_lot_oz:
                oz = math.floor(budget / per_oz / rk.min_lot_oz + 1e-9) * rk.min_lot_oz
            else:
                oz = budget / per_oz
            if rk.floor_min_lot and rk.min_lot_oz and oz < rk.min_lot_oz \
                    and rk.min_lot_oz * per_oz <= full_budget:
                oz = rk.min_lot_oz
            if oz <= 0 or budget <= 0 and not rk.floor_min_lot:
                continue
            # fresh-budget check (daily stop includes the new trade's risk)
            if (day_eq - eq) + oz * per_oz > day_eq * rk.daily_pct / 100:
                continue
            entry = O[i] + (sp if s.side == 1 else 0) + s.side * SLIP
            pos.append(dict(ei=i, si=s.i, side=s.side, entry=entry,
                            sl=entry - s.side * s.stop, tp=entry + s.side * s.stop * s.target_r,
                            oz=oz, risk=oz * per_oz, t=t, strat=s.strat))
            seen.add(key)
    df = pd.DataFrame(trades, columns=["time", "strat", "r", "pnl", "regime", "hour"])
    return df, eq


def metrics(df, start_eq=1000.0, end_eq=None):
    if df.empty:
        return dict(n=0)
    r = df.r.to_numpy()
    w, l = r[r > 0].sum(), -r[r < 0].sum()
    eqc = start_eq + df.pnl.cumsum().to_numpy()
    peak = np.maximum.accumulate(np.concatenate([[start_eq], eqc]))[1:]
    dd = float(((peak - eqc) / peak).max() * 100)
    rng = np.random.default_rng(1)
    boots = rng.choice(r, size=(4000, len(r)), replace=True).mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    months = max(1.0, (df.time.max() - df.time.min()).days / 30.4)
    return dict(n=len(r), per_month=round(len(r) / months, 1), win=round(100 * (r > 0).mean(), 1),
                pf=round(w / l, 2) if l else None, exp_r=round(r.mean(), 3),
                ci95=(round(lo, 3), round(hi, 3)), tot_r=round(r.sum(), 1),
                net=round(float(df.pnl.sum()), 0), max_dd=round(dd, 1),
                recovery=round(float(df.pnl.sum()) / (dd / 100 * start_eq), 2) if dd > 0 else None)
