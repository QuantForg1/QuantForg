import sys; sys.path.insert(0,'.')
from quantforg_harness_v2 import *
S={'A':s_trend_breakout(),'B':s_trend_pullback(),'C':s_breakout_retest(),'D':s_range()}
big=dict(start_eq=100000.0, min_lot_oz=0)
def show(name, sigs, rk, which=('DESIGN','TEST')):
    out=[]
    for w in which:
        df,_=simulate(sigs,rk,**({'end':SPLIT} if w=='DESIGN' else {'start':SPLIT}))
        m=metrics(df,rk.start_eq); out.append(f"{w}: n={m['n']} win={m['win']}% PF={m['pf']} R/t={m['exp_r']} CI={m['ci95']} totR={m['tot_r']} DD={m['max_dd']}%")
    print(f"{name:34s}", ' | '.join(out))
# --- regime walk-forward: learn allowed regimes on DESIGN only
allowed={}
for k in 'ABCD':
    df,_=simulate(S[k],Risk(**big),end=SPLIT)
    g=df.groupby('regime').r.agg(['count','mean'])
    allowed[k]=set(g[(g['count']>=40)&(g['mean']>0.05)].index)
    print(k,'DESIGN by regime:',{r:(int(c),round(m,3)) for r,(c,m) in g.iterrows()},'-> allowed',sorted(allowed[k]))
print()
show('A+C, C only STRONG regimes', S['A']+S['C'], Risk(**big, regime_filter={'A_breakout':set(REG),'C_retest':{'STRONG_UP','STRONG_DOWN'}}))
show('D adaptive (regime-learned A,B,C,D)', S['A']+S['B']+S['C']+S['D'], Risk(**big, regime_filter={'A_breakout':allowed['A'],'B_pullback':allowed['B'],'C_retest':allowed['C'],'D_range':allowed['D']}))
show('A regime-learned only', S['A'], Risk(**big, regime_filter={'A_breakout':allowed['A']}))
import pickle; pickle.dump(allowed,open('allowed.pkl','wb'))
