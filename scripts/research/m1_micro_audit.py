"""Audit of the production M1 micro-scalping engine on uploaded M1 bars.

Runs the real ``detect_setup`` + cost gate from app/domain/.../m1_micro on
every closed M1 bar. Higher-timeframe bias = M15 EMA50 vs EMA200 (the same
regime the 2R core uses). Entry: next bar open (+spread for buys),
stop/target from the setup, intrabar stop first when both touch, max hold
60 bars, $0.05 slippage each side as the engine assumes. Output: R per trade.
"""
import sys
from decimal import Decimal

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from app.domain.institutional_trading.m1_micro.costs import cost_cleared, round_trip_cost  # noqa: E402
from app.domain.institutional_trading.m1_micro.signals import Bar, detect_setup  # noqa: E402

import os
GROSS = os.environ.get("GROSS") == "1"
STRICT = float(os.environ.get("COSTX", "1.5"))
UP = "/mnt/user-data/uploads/"
m1 = pd.read_csv(UP + "69ce1436-XAUUSD_M1.csv", parse_dates=["time"])
m15 = pd.read_csv(UP + "9087867f-XAUUSD_M15.csv", parse_dates=["time"])
m1["spr"] = m1["spread"] / 1000.0
if GROSS:
    m1["spr_gate"] = m1["spr"]
    m1["spr"] = 0.0
m15["e50"] = m15.close.ewm(span=50, adjust=False).mean()
m15["e200"] = m15.close.ewm(span=200, adjust=False).mean()
m15["bias"] = np.where(m15.e50 > m15.e200, "up", "down")
# bias known only after the M15 bar closes
m15["avail"] = m15.time + pd.Timedelta(minutes=15)
m1 = pd.merge_asof(m1.sort_values("time"), m15[["avail", "bias"]].rename(columns={"avail": "time"}),
                   on="time", direction="backward")
SLIP = 0.0 if GROSS else 0.05
HOLD = 60
o, h, l, c, s = (m1[k].to_numpy() for k in ("open", "high", "low", "close", "spr"))
bias = m1["bias"].fillna("flat").to_numpy()
trades = []
i = 20
n = len(m1)
last_id = ""
while i < n - 2:
    bars = [Bar(Decimal(str(o[j])), Decimal(str(h[j])), Decimal(str(l[j])), Decimal(str(c[j])))
            for j in range(i - 13, i + 1)]
    spread = Decimal(str(m1["spr_gate"].iat[i] if GROSS else s[i]))
    st = detect_setup(bars, higher_timeframe_bias=bias[i], spread=spread)
    if st is None or st.signal_id == last_id:
        i += 1
        continue
    cost = round_trip_cost(spread=spread, slippage_points=Decimal("0.05"))
    e = o[i + 1] + (s[i + 1] + SLIP if st.side == "BUY" else -SLIP)
    stop, tgt = float(st.stop), float(st.target)
    risk = (e - stop) if st.side == "BUY" else (stop - e)
    if risk <= 0 or not cost_cleared(target_distance=Decimal(str(abs(tgt - e))), cost=cost,
                                    multiple=Decimal(str(STRICT))):
        i += 1
        continue
    last_id = st.signal_id
    exit_px, k = None, i + 1
    for k in range(i + 1, min(i + 1 + HOLD, n)):
        if st.side == "BUY":  # long exits at bid
            if l[k] <= stop:
                exit_px = stop - SLIP; break
            if h[k] >= tgt:
                exit_px = tgt - SLIP; break
        else:  # short exits at ask = bid + spread
            if h[k] + s[k] >= stop:
                exit_px = stop + SLIP; break
            if l[k] + s[k] <= tgt:
                exit_px = tgt + SLIP; break
    if exit_px is None:
        exit_px = c[k] - SLIP if st.side == "BUY" else c[k] + s[k] + SLIP
    pnl = (exit_px - e) if st.side == "BUY" else (e - exit_px)
    trades.append(dict(time=m1.time[i], setup=st.name, side=st.side, risk=risk,
                       cost=float(cost), r=pnl / risk, hour=m1.time[i].hour))
    i = k + 1  # one position at a time
t = pd.DataFrame(trades)
t.to_csv("/tmp/m1_audit_trades.csv", index=False)
days = (m1.time.iloc[-1] - m1.time.iloc[0]).days
print(f"period {m1.time.iloc[0].date()}..{m1.time.iloc[-1].date()} ({days} d), trades {len(t)}"
      f" ({len(t)/days*7:.0f}/week)")
def summ(x):
    w, lo = x[x > 0].sum(), -x[x < 0].sum()
    return f"n={len(x)} win={100*(x>0).mean():.1f}% avgR={x.mean():+.3f} PF={w/lo if lo else float('nan'):.2f} totR={x.sum():+.1f}"
print("ALL", summ(t.r))
print("median stop $%.2f, median cost $%.2f, cost/stop %.0f%%" % (t.risk.median(), t.cost.median(),
      100 * (t.cost / t.risk).median()))
for k, g in t.groupby("setup"):
    print(" ", k, summ(g.r))
rng = np.random.default_rng(7)
bs = [rng.choice(t.r.to_numpy(), len(t)).mean() for _ in range(4000)]
print("avgR 95%% CI %.3f..%.3f" % tuple(np.percentile(bs, [2.5, 97.5])))
# same trades with zero spread/slippage = gross edge of the signal
