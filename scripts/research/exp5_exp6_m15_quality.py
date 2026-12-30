"""Exp5 (2026-12-30): new candidate filters for the live M15 2R breakout.
Rules fixed here BEFORE any result is seen. Selection rule (pre-registered):
a variant is a candidate only if on DESIGN it beats baseline by >=10% in total R
AND PF; it is adopted only if on TEST its PF >= baseline PF and max DD is not
worse by more than 3 points."""

import sys

sys.path.insert(0, "/home/claude/quantforg/scripts/research")
import numpy as np, pandas as pd
import quantforg_harness_v2 as h

C, H, L, A, T = h.C, h.H, h.L, h.A, h.T
E50, E200, H_UP, H_DN = h.E50, h.E200, h.H_UP, h.H_DN
Sig = h.Sig

# H4 context from closed H1 bars
h1 = h.H1.set_index("time")
h4 = (
    h1.resample("4h", label="left", closed="left")
    .agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    .dropna()
    .reset_index()
)
h4c = h4.close.to_numpy()
h4["e50"], h4["e200"] = h.ema(h4c, 50), h.ema(h4c, 200)
h4["avail"] = h4.time + pd.Timedelta(hours=4)
cx = pd.merge_asof(
    h.M15[["time"]], h4[["avail", "e50", "e200"]], left_on="time", right_on="avail"
)
H4_UP = (cx.e50 > cx.e200).to_numpy()
H4_DN = (cx.e50 < cx.e200).to_numpy()

ATR100 = pd.Series(A).rolling(100).mean().to_numpy()
hi = {n: pd.Series(H).rolling(n).max().shift().to_numpy() for n in (20, 40, 55)}
lo = {n: pd.Series(L).rolling(n).min().shift().to_numpy() for n in (20, 40, 55)}


def gen(extra_long, extra_short, name, ensemble=False):
    out = []
    for i in range(210, len(C) - 1):
        if ensemble:
            up = sum(C[i] > hi[n][i] for n in (20, 40, 55)) >= 2
            dn = sum(C[i] < lo[n][i] for n in (20, 40, 55)) >= 2
        else:
            up, dn = C[i] > hi[20][i], C[i] < lo[20][i]
        if E50[i] > E200[i] and up and H_UP[i] and extra_long(i):
            out.append(Sig(i, 1, 2 * A[i], 2.0, name))
        elif E50[i] < E200[i] and dn and H_DN[i] and extra_short(i):
            out.append(Sig(i, -1, 2 * A[i], 2.0, name))
    return out


yes = lambda i: True
variants = {
    "baseline (live)": gen(yes, yes, "A"),
    "V1 H4 trend agrees": gen(lambda i: H4_UP[i], lambda i: H4_DN[i], "V1"),
    "V2 Donchian 20/40/55 vote": gen(yes, yes, "V2", ensemble=True),
    "V3 vol expanding ATR14>=ATR100": gen(
        lambda i: A[i] >= ATR100[i], lambda i: A[i] >= ATR100[i], "V3"
    ),
    "V4 1-day momentum agrees": gen(
        lambda i: C[i] > C[i - 96], lambda i: C[i] < C[i - 96], "V4"
    ),
}
rk = h.Risk(risk_pct=1.0, min_lot_oz=0.0, daily_pct=3.0)
rows = []
for name, sigs in variants.items():
    for part, (s, e) in {"DESIGN": (None, h.SPLIT), "TEST": (h.SPLIT, None)}.items():
        df, _ = h.simulate(sigs, rk, start=s, end=e)
        m = h.metrics(df)
        rows.append(
            dict(
                variant=name,
                part=part,
                n=m["n"],
                win=m["win"],
                pf=m["pf"],
                exp_r=m["exp_r"],
                ci95=m["ci95"],
                tot_r=m["tot_r"],
                max_dd=m["max_dd"],
            )
        )
print(pd.DataFrame(rows).to_string(index=False))


# ---- Exp6: follow-up picked on DESIGN numbers (TEST of V1/V2 alone already
# seen above, so this TEST is not fully untouched) + stress test.
v12 = gen(lambda i: H4_UP[i], lambda i: H4_DN[i], "V12", ensemble=True)
rows = []
for stress, rk6 in {
    "normal": h.Risk(risk_pct=1.0, min_lot_oz=0.0, daily_pct=3.0),
    "spread x2 + 1-bar delay": h.Risk(
        risk_pct=1.0, min_lot_oz=0.0, daily_pct=3.0, spread_mult=2.0, delay_bars=1
    ),
}.items():
    for name, sigs in {
        "baseline (live)": variants["baseline (live)"],
        "V1+V2": v12,
    }.items():
        for part, (s, e) in {
            "DESIGN": (None, h.SPLIT),
            "TEST": (h.SPLIT, None),
        }.items():
            df, _ = h.simulate(sigs, rk6, start=s, end=e)
            m = h.metrics(df)
            rows.append(
                dict(
                    stress=stress,
                    variant=name,
                    part=part,
                    n=m["n"],
                    pf=m["pf"],
                    exp_r=m["exp_r"],
                    tot_r=m["tot_r"],
                    max_dd=m["max_dd"],
                )
            )
print(pd.DataFrame(rows).to_string(index=False))
