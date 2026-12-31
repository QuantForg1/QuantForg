from lab import *
PER={'19-22':(2019,2022),'23-24':(2023,2024),'2025':(2025,2025),'2026':(2026,2026)}
def row(d):
    return ' '.join(f"{p}:{d.R[(d.year>=a)&(d.year<=b)].mean():+.3f}({((d.year>=a)&(d.year<=b)).sum()})" for p,(a,b) in PER.items())
print('== exits stage 2 (mean R)')
W={'A 2R':{},'struct TP4':dict(mode=2,tp=4),'struct TP5':dict(mode=2,tp=5),'struct TP3':dict(mode=2,tp=3),'hybrid3 TP4':dict(mode=4,k=3,tp=4),'ATR4 TP4':dict(mode=1,k=4,tp=4),
'TP4 fixed':dict(tp=4.),'struct TP4 +lock2>1':dict(mode=2,tp=4,lk=2.,lkr=1.),'struct TP4 +lock2>.5':dict(mode=2,tp=4,lk=2.,lkr=.5),'struct TP4 +BE1.5':dict(mode=2,tp=4,be=1.5),'struct TP4 +BE2':dict(mode=2,tp=4,be=2.),'struct@.5 TP4':dict(mode=2,tp=4,start=.5),'struct@1.5 TP4':dict(mode=2,tp=4,start=1.5),'struct TP4 buf0':dict(mode=2,tp=4,buf=0.),'struct TP4 buf.5':dict(mode=2,tp=4,buf=.5),'struct TP4 +rev':dict(mode=2,tp=4,rev=1),'LIVE':dict(be=1.,lk=1.5)}
for tf in('H1','M15','M5'):
    S=setup(tf)
    for n,kw in W.items():
        d=go(S,P(tf,**kw)); y=d[d.year>=2025]; g=y[y.mfe>=1]; k=met(nonoverlap(y,2))
        print(tf,n.ljust(22),row(d),f"| reached1R->loss {100*(g.R<-.2).mean():.0f}% BEish {100*(abs(g.R)<=.2).mean():.0f}% | port n={k['n']} win={k['win']} pf={k['pf']} tot={k['tot']} dd={k['dd']} strk={k['strk']}")
print('\n== where the edge is: M15 / M5 mean R (exit A) by condition')
D1=bars(1440); 
def dctx(b,x): j=np.searchsorted(D1['end'],b['end'],side='right')-1; return np.where(j>=0,x[np.maximum(j,0)],np.nan)
de=pd.Series(D1['c']); D1ma=(de-de.ewm(span=50,adjust=False).mean()).to_numpy(); atrp=pd.Series(B['H1']['a']/B['H1']['c']*1e4); vr=(atrp/atrp.rolling(2000,min_periods=500).median()).to_numpy(); B['H1']['ap']=atrp.to_numpy(); B['H1']['vr']=vr
for tf in('H1','M15','M5'):
    S=setup(tf); d=go(S,P(tf)); b=B[tf]; j=S['j']
    d['cost']=(.51+.2)/d['stop']; d['h1sep']=ctx(b,'H1','sep')[j]; d['h4sep']=(ctx(b,'H4','sep')*ctx(b,'H4','reg'))[j]*d.side; d['dtr']=np.sign(dctx(b,D1ma)[j])*d.side; d['ap']=ctx(b,'H1','ap')[j]; d['vr']=ctx(b,'H1','vr')[j]
    d['sess']=pd.cut(d.hour,[-1,6,11,16,23],labels=['asia','ldn','ny','late'])
    d['cb']=pd.cut(d.cost,[0,.03,.05,.08,.12,.2,1]); d['s1']=pd.cut(d.h1sep,[0,1,2,3,5,99]); d['s4']=pd.cut(d.h4sep,[-99,0,1,2,4,99]); d['apb']=pd.cut(d.ap,[0,10,15,20,30,999]); d['vrb']=pd.cut(d.vr,[0,.7,1,1.4,99]); d['per']=np.select([d.year<=2022,d.year<=2024,d.year==2025],['a19-22','b23-24','c2025'],'d2026')
    for k in('cb','apb','vrb','s1','s4','dtr','side','sess'):
        t=d.pivot_table(index=k,columns='per',values='R',aggfunc=['mean','size'],observed=True).round(2); print(tf,k); print(t.to_string(header=(k=='cb')))
