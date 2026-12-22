import sys; sys.path.insert(0,'.')
from quantforg_harness_v2 import *
import time
t0=time.time()
S={'A':s_trend_breakout(),'B':s_trend_pullback(),'C':s_breakout_retest(),'D':s_range()}
print({k:len(v) for k,v in S.items()}, round(time.time()-t0,1),'s')
big=dict(start_eq=100000.0, min_lot_oz=0)  # R-unit view (no min-lot effects)
print("== Reproduction: A over full 2 years (1% risk, fractional size) ==")
df,_=simulate(S['A'],Risk(**big)); print(metrics(df,100000))
for tr in (1.0,1.5,3.0):
    s=[Sig(x.i,x.side,x.stop,tr,x.strat) for x in S['A']]
    df,_=simulate(s,Risk(**big)); print(f"target {tr}R",metrics(df,100000))
print("== Standalone, DESIGN year vs untouched TEST year ==")
for k,v in S.items():
    d1,_=simulate(v,Risk(**big),end=SPLIT); d2,_=simulate(v,Risk(**big),start=SPLIT)
    print(k,'DESIGN',metrics(d1,100000)); print(k,'TEST  ',metrics(d2,100000))
