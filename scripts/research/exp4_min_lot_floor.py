import sys; sys.path.insert(0,'.')
from quantforg_harness_v2 import *
A=s_trend_breakout()
base=dict(start_eq=1000.0)
def row(name, rk, period=None):
    kw={'start':SPLIT} if period=='TEST' else {}
    df,eq=simulate(A,rk,**kw); m=metrics(df,rk.start_eq)
    print(f"{period or 'FULL':4s} {name:50s} n={m['n']:4d} /mo={m['per_month']:5.1f} PF={m['pf']} end=${eq:,.0f} maxDD={m['max_dd']}%")
for period in (None,'TEST'):
    row("2% no protections", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6), period)
    row("2% pause3/12h + MA30 (LIVE NOW, no floor)", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,streak_pause=(3,12),equity_ma=30), period)
    row("2% pause3/12h + MA30 + min-lot floor (FIX)", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,streak_pause=(3,12),equity_ma=30,floor_min_lot=True), period)
    row("2% reduce-after-2 + min-lot floor", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,reduce_after=2,floor_min_lot=True), period)
    row("2% reduce-after-2 + pause3/12h + floor", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,reduce_after=2,streak_pause=(3,12),floor_min_lot=True), period)
    row("2% reduce2 + pause + MA30 + floor", Risk(**base,risk_pct=2,agg_pct=4,daily_pct=6,reduce_after=2,streak_pause=(3,12),equity_ma=30,floor_min_lot=True), period)
