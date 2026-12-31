from sim import *
import sim
from numba import prange
@njit(cache=True)
def many(e0s,sides,stops,bis,ents,P,O,H,L,C,ts,a1,a2,a3,a4,a5,a6,a7,a8,bend):
    n=len(e0s); R=np.zeros(n); W=np.zeros(n,np.int64); X=np.zeros(n,np.int64); MF=np.zeros(n); MA=np.zeros(n)
    spr,tstop,tp_r,be_r,be_cost,lk_at,lk_r,mode,k,start_r,buf,pt_r,pt_f,touch,rev,delay=P
    for q in range(n):
        R[q],W[q],X[q],MF[q],MA[q]=run(e0s[q],sides[q],stops[q],spr,tstop,tp_r,be_r,be_cost,lk_at,lk_r,int(mode),k,start_r,buf,pt_r,pt_f,touch,rev,O,H,L,C,ts,int(bis[q]),a1,a2,a3,a4,a5,a6,a7,a8,bend,ents[q],int(delay))
    return R,W,X,MF,MA
for tf in('M5','M15','H1'):
    b=B[tf]; b['hh22']=pd.Series(b['h']).rolling(22).max().to_numpy(); b['ll22']=pd.Series(b['l']).rolling(22).min().to_numpy()
SPR=.51
def P(tf,tp=2.,be=0.,cost=None,lk=0.,lkr=.5,mode=0,k=3.,start=1.,buf=.25,pt=0.,ptf=.5,touch=1,rev=0,spr=SPR,delay=0,ts_=None):
    t={'M5':1440,'M15':1440,'H1':0}[tf] if ts_ is None else ts_
    return (spr,t,tp,be,(spr+.05) if cost is None else cost,lk,lkr,float(mode),float(k),start,buf,pt,ptf,float(touch),float(rev),float(delay))
def setup(tf,s=None,mult=2.):
    b=B[tf]; s=signals(tf)[0] if s is None else s; j=np.flatnonzero(s!=0); e=b['last'][j]; ok=e<len(O)-2; j=j[ok]; e=e[ok]
    ok=(ts[e]-b['end'][j])<=b['n']   # skip signals followed by a market gap
    j=j[ok];e=e[ok]
    return dict(tf=tf,j=j,e=e,side=s[j].astype(float),stop=mult*b['a'][j],ent=ts[e].astype(np.int64))
def go(S,p):
    b=B[S['tf']]
    R,W,X,MF,MA=many(S['e'],S['side'],S['stop'],S['j'],S['ent'],p,O,H,L,C,ts,b['hh22'],b['ll22'],b['a'],b['sl'],b['sh'],b['c'],b['lo10'],b['hi10'],b['end'])
    return pd.DataFrame(dict(R=R,why=W,x=X,mfe=MF,mae=MA,e=S['e'],side=S['side'],stop=S['stop'],t=ts[S['e']],year=YEAR[S['e']],hour=HOUR[S['e']]))
def nonoverlap(d,cap=1):
    keep=np.zeros(len(d),bool); op=[]
    for i,(e,x) in enumerate(zip(d.e.values,d.x.values)):
        op=[y for y in op if y>=e]
        if len(op)<cap: keep[i]=True; op.append(x)
    return d[keep]
def met(d):
    r=d.R.values
    if len(r)==0: return dict(n=0)
    g=r[r>0].sum(); l=-r[r<0].sum(); q=np.cumsum(r); dd=(np.maximum.accumulate(np.r_[0,q])-np.r_[0,q]).max()
    s=0;m=0
    for v in r:
        s=s+1 if v<0 else 0; m=max(m,s)
    return dict(n=len(r),win=round((r>0).mean()*100,1),pf=round(g/l,2) if l else 9,exp=round(r.mean(),3),se=round(r.std()/len(r)**.5,3),tot=round(r.sum(),1),dd=round(dd,1),strk=m,avgW=round(r[r>0].mean(),2),avgL=round(r[r<0].mean(),2))
