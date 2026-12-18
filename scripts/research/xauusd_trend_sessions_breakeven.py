import sys, math, json
sys.path.insert(0,'.')
from xauusd_trend_backtest import *

def simulate2(d, signals, *, start_eq=100000.0, max_pos=2, max_hold=None, be_r=None, skip_hours=(), risk_pct=1.0, agg_pct=2.0, daily_pct=3.0):
    sigs={}
    for s in signals: sigs.setdefault(s[0],[]).append(s)
    eq=start_eq; open_pos=[]; trades=[]
    day=None; dse=eq; halted=False
    O,H,L,C,SP,T=(d[c].to_numpy() for c in ("open","high","low","close","spread_px","time"))
    for i in range(len(d)):
        t=pd.Timestamp(T[i])
        if t.date()!=day: day,dse,halted=t.date(),eq,False
        still=[]
        for p in open_pos:
            if i<=p['ei']: still.append(p); continue
            s=p['side']
            hit_sl=(L[i]<=p['sl']) if s==1 else (H[i]+SP[i]>=p['sl'])
            hit_tp=(H[i]>=p['tp']) if s==1 else (L[i]+SP[i]<=p['tp'])
            px=None
            if hit_sl: px=p['sl']-s*SLIP
            elif hit_tp: px=p['tp']-s*SLIP
            elif max_hold and i-p['ei']>=max_hold: px=C[i]-s*SLIP
            if px is None:
                if be_r and not p['be']:
                    fav=(H[i]-p['entry']) if s==1 else (p['entry']-(L[i]+SP[i]))
                    if fav>=be_r*p['stop']:
                        p['sl']=p['entry']+s*(SP[i]+0.05); p['be']=True
                still.append(p); continue
            pnl=(px-p['entry'])*s*p['lots']*OZ_PER_LOT; eq+=pnl
            trades.append({'time':p['t'],'pnl':pnl,'r':pnl/p['risk']})
        open_pos=still
        if dse-eq>=dse*daily_pct/100: halted=True
        for (si,side,stop,tr) in sigs.get(i-1,[]):
            if halted or len(open_pos)>=max_pos or not stop>0: continue
            if pd.Timestamp(T[i-1]).hour in skip_hours: continue
            entry=O[i]+(SP[i] if side==1 else 0)+side*SLIP
            budget=min(eq*risk_pct/100, eq*agg_pct/100-sum(p['risk'] for p in open_pos))
            per=(stop+SP[i]+2*SLIP)*OZ_PER_LOT
            lots=math.floor(budget/per/0.01+1e-9)*0.01
            if lots<0.01: continue
            open_pos.append({'ei':i,'side':side,'entry':entry,'sl':entry-side*stop,'tp':entry+side*stop*tr,'stop':stop,'lots':lots,'risk':lots*per,'t':t,'be':False})
    return pd.DataFrame(trades)

up="/mnt/user-data/uploads/"
h1=load(up+"59d1d199-XAUUSD_H1.csv"); m15=load(up+"9087867f-XAUUSD_M15.csv")
sh=sig_trend_h1(h1); sm=sig_trend_h1(m15)
late=(21,22,23)
out={}
for name,d,s,mh in [('H1',h1,sh,None),('M15',m15,sm,96)]:
    for label,kw in [('base',{}),('skip21-24',{'skip_hours':late}),('BE@1R',{'be_r':1.0}),('BE@1.5R',{'be_r':1.5}),('skip+BE@1R',{'skip_hours':late,'be_r':1.0})]:
        tr=simulate2(d,s,max_hold=mh,**kw)
        st=stats(tr,100000.0); hv=by_half_year(tr)
        st['halves_pos']=sum(1 for v in hv.values() if v['exp_r']>0); st['halves']=len(hv)
        out[f'{name} {label}']=st
        print(name,label,st)
json.dump(out,open('results_sessions_be.json','w'),indent=1,default=str)
