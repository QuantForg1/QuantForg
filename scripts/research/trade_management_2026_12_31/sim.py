import numpy as np,pandas as pd
from numba import njit
M=pd.read_pickle('m1.pkl')
ts=M.srv.values.astype('datetime64[m]').astype(np.int64); O,H,L,C=(M[k].to_numpy(float) for k in 'ohlc')
YEAR=M.srv.dt.year.to_numpy(); HOUR=M.utc.dt.hour.to_numpy()
SLIP=.10
def bars(mins):
    b=ts//mins*mins; i=np.flatnonzero(np.r_[True,b[1:]!=b[:-1]]); e=np.r_[i[1:],len(b)]
    return dict(t=b[i],end=b[i]+mins,first=i,last=e,o=O[i],h=np.maximum.reduceat(H,i),l=np.minimum.reduceat(L,i),c=C[e-1],n=mins)
def ema_w(x,span,N):          # EMA seeded on a rolling window of N bars, as the robot does
    a=2/(span+1); return ewm_w(x,a,N)
def ewm_w(x,a,N):
    f=pd.Series(x).ewm(alpha=a,adjust=False).mean().to_numpy(); out=f.copy()
    k=(1-a)**(N-1); out[N-1:]=f[N-1:]-k*(f[:len(f)-N+1]-x[:len(x)-N+1]); return out
def atr(b,N=259):
    pc=np.r_[np.nan,b['c'][:-1]]; tr=np.fmax(b['h']-b['l'],np.fmax(abs(b['h']-pc),abs(b['l']-pc)))
    return ewm_w(tr,1/14,N)
B={n:bars(m) for n,m in dict(M5=5,M15=15,H1=60,H4=240).items()}
for k,b in B.items():
    N=600 if k=='H4' else 259
    b['f']=ema_w(b['c'],50,N); b['s']=ema_w(b['c'],200,N); b['a']=atr(b,N); b['reg']=np.sign(b['f']-b['s']); b['sep']=abs(b['f']-b['s'])/b['a']
    for n in (10,20,40,55):
        b[f'hi{n}']=pd.Series(b['h']).rolling(n).max().shift().to_numpy(); b[f'lo{n}']=pd.Series(b['l']).rolling(n).min().shift().to_numpy()
def ctx(b,htf,key):           # value on the last CLOSED higher-timeframe bar at the close of b
    h=B[htf]; j=np.searchsorted(h['end'],b['end'],side='right')-1; v=np.where(j>=0,h[key][np.maximum(j,0)],np.nan); return v
def signals(tf,raw=False):
    b=B[tf]; up=(b['reg']>0)&(b['c']>b['hi20']); dn=(b['reg']<0)&(b['c']<b['lo20']); s=up*1-dn*1
    ok=np.arange(len(s))>=700*3
    r=dict(raw=s*ok)
    if tf=='H1': f=b['sep']>=1; r['strength']=s*ok*f; s=s*f
    if tf=='M15':
        s1=s*(ctx(b,'H1','reg')==s); r['h1']=s1*ok; s2=s1*(ctx(b,'H4','reg')==s1); r['h4']=s2*ok
        vu=sum((b['c']>b[f'hi{n}']).astype(int) for n in(20,40,55))>=2; vd=sum((b['c']<b[f'lo{n}']).astype(int) for n in(20,40,55))>=2
        s=s2*np.where(s2>0,vu,vd); r['vote']=s*ok
    if tf=='M5':
        s1=s*(ctx(b,'H1','sep')>=1); r['h1strong']=s1*ok; s=s1*(ctx(b,'H1','reg')==s1)*(ctx(b,'M15','reg')==s1); r['agree']=s*ok
    return s*ok,r
def swing(tf,k=3):           # last CONFIRMED swing low/high known at close of each bar
    b=B[tf]; w=2*k+1; lo=pd.Series(b['l']); hi=pd.Series(b['h'])
    pl=np.where(lo.shift(k)==lo.rolling(w).min(),lo.shift(k),np.nan); ph=np.where(hi.shift(k)==hi.rolling(w).max(),hi.shift(k),np.nan)
    return pd.Series(pl).ffill().to_numpy(),pd.Series(ph).ffill().to_numpy()
for k in('M5','M15','H1'): B[k]['sl'],B[k]['sh']=swing(k)
@njit(cache=True)
def run(e0,side,stopd,spr,tstop,tp_r,be_r,be_cost,lk_at,lk_r,mode,k,start_r,buf,pt_r,pt_f,touch,rev, O,H,L,C,ts,bi,bh22,bl22,ba,bsl,bsh,bc,blo10,bhi10,bend,entry_ts,delay):
    # returns R, exit reason, exit index, mfe R, mae R
    i=e0+delay
    ent=O[i]+(spr if side>0 else 0)+side*SL; sl=ent-side*stopd; tp=ent+side*stopd*tp_r if tp_r>0 else 0.
    risk=stopd+spr+2*SL; best=0.;worst=0.; got=0.;frac=1.; n=len(O); j=bi
    while i<n:
        # bid path; shorts exit at ask
        if side>0:
            if L[i]<=sl: px=min(sl,O[i])-SL; return got+frac*(px-ent)/risk,(1 if sl<ent else 2),i,best,worst
            if tp>0 and H[i]>=tp: return got+frac*(tp-SL-ent)/risk,3,i,best,worst
            fav=H[i]-ent; adv=L[i]-ent; now=C[i]-ent
        else:
            if H[i]+spr>=sl: px=max(sl,O[i]+spr)+SL; return got+frac*(ent-px)/risk,(1 if sl>ent else 2),i,best,worst
            if tp>0 and L[i]+spr<=tp: return got+frac*(ent-tp-SL)/risk,3,i,best,worst
            if tp>0 and touch and L[i]<=tp: return got+frac*(ent-(tp+spr+SL))/risk,3,i,best,worst
            fav=ent-(L[i]+spr); adv=ent-(H[i]+spr); now=ent-(C[i]+spr)
        best=max(best,fav/stopd); worst=min(worst,adv/stopd)
        if tstop>0 and ts[i]-entry_ts>=tstop: return got+frac*(now-SL)/risk,4,i,best,worst
        if pt_r>0 and frac==1. and now>=pt_r*stopd:
            got+=pt_f*(now-SL)/risk; frac=1-pt_f
        nsl=sl
        if be_r>0 and now>=be_r*stopd:
            nsl=ent+side*be_cost
        if lk_at>0 and now>=lk_at*stopd:
            v=ent+side*lk_r*stopd
            nsl=max(nsl,v) if side>0 else min(nsl,v)
        while j+1<len(bend) and bend[j+1]<=ts[i]+1: j+=1
        if mode>0 and best>=start_r:
            if mode==1: t=(ent+side*best*stopd)-side*k*ba[j]
            elif mode==2: t=(bsl[j]-buf*ba[j]) if side>0 else (bsh[j]+buf*ba[j]+spr)
            elif mode==3: t=(bh22[j]-k*ba[j]) if side>0 else (bl22[j]+k*ba[j]+spr)
            else:
                a=(ent+side*best*stopd)-side*k*ba[j]; s=(bsl[j]-buf*ba[j]) if side>0 else (bsh[j]+buf*ba[j]+spr)
                t=min(a,s) if side>0 else max(a,s)
            if t==t: nsl=max(nsl,t) if side>0 else min(nsl,t)
        # stop only tightens and must stay on the right side of price
        if side>0:
            if nsl>sl and nsl<C[i]: sl=nsl
        else:
            if nsl<sl and nsl>C[i]+spr: sl=nsl
        if rev and ts[i]+1==bend[j] and best>=0.5:
            if (side>0 and bc[j]<blo10[j]) or (side<0 and bc[j]>bhi10[j]): return got+frac*(now-SL)/risk,5,i,best,worst
        i+=1
    return got,9,n-1,best,worst
SL=.10
