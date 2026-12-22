import sys; sys.path.insert(0,'.')
from quantforg_harness_v2 import *
A=s_trend_breakout()
def row(name, rk, sigs=A, period=None):
    kw={'start':SPLIT} if period=='TEST' else {}
    df,eq=simulate(sigs,rk,**kw); m=metrics(df,rk.start_eq)
    if m['n']==0: print(f"{name:52s} NO TRADES (min lot 0.01 risks more than the budget)"); return
    print(f"{name:52s} n={m['n']:4d}/mo={m['per_month']:5.1f} win={m['win']}% PF={m['pf']} end=${eq:,.0f} net={m['net']:+,.0f} maxDD={m['max_dd']}%")
base=dict(start_eq=1000.0)
print("=== $1,000 account, real 0.01-lot minimum, FULL 2 years, strategy A ===")
for r in (0.5,0.75,1.0,2.0):
    row(f"risk {r}%  agg {2*r}%  daily 6%", Risk(**base,risk_pct=r,agg_pct=2*r,daily_pct=6))
print("--- daily stop experiments at 2% risk ---")
for d in (3,4,6):
    row(f"risk 2% daily {d}%", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=d))
print("--- protections at 2% risk, daily 6% ---")
row("2% + pause 12h after 3 losses", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,streak_pause=(3,12)))
row("2% + reduce after 2 losses", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,reduce_after=2))
row("2% + equity-MA30 halving", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,equity_ma=30))
row("2% + pause3/12h + MA30 (LIVE NOW)", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,streak_pause=(3,12),equity_ma=30))
row("1% + pause3/12h + MA30, daily 3%", Risk(**base,risk_pct=1,agg_pct=2,daily_pct=3,streak_pause=(3,12),equity_ma=30))
row("1% + pause3/12h + MA30, daily 4%", Risk(**base,risk_pct=1,agg_pct=2,daily_pct=4,streak_pause=(3,12),equity_ma=30))
row("1% agg 1% (1 position) + pause + MA30", Risk(**base,risk_pct=1,agg_pct=1,daily_pct=4,max_pos=1,streak_pause=(3,12),equity_ma=30))
print("=== Same configs on the untouched TEST year only ===")
for name,rk in [("A 2% LIVE NOW",Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,streak_pause=(3,12),equity_ma=30)),
                ("A 2% no protections",Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6)),
                ("A 1% + protections, daily 4%",Risk(**base,risk_pct=1,agg_pct=2,daily_pct=4,streak_pause=(3,12),equity_ma=30))]:
    row(name, rk, period='TEST')
print("=== Stress (R view, full period, 1% fractional) ===")
big=dict(start_eq=100000.0,min_lot_oz=0)
for name,rk in [("baseline",Risk(**big)),("spread x2",Risk(**big,spread_mult=2)),("1-bar execution delay",Risk(**big,delay_bars=1)),("spread x2 + delay",Risk(**big,spread_mult=2,delay_bars=1))]:
    df,_=simulate(A,rk); m=metrics(df,100000); print(f"{name:26s} n={m['n']} PF={m['pf']} R/t={m['exp_r']} CI={m['ci95']} totR={m['tot_r']}")
