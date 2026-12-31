from lab import *
EX={'LIVE now':dict(be=1.,lk=1.5),'A fixed 2R':{},'struct TP4':dict(mode=2,tp=4.),'struct TP4+BE2':dict(mode=2,tp=4.,be=2.),'struct TP3':dict(mode=2,tp=3.),'TP4 fixed':dict(tp=4.)}
SS={tf:setup(tf) for tf in('H1','M15','M5')}
RES={(tf,n):go(SS[tf],P(tf,**kw)) for tf in SS for n,kw in EX.items()}
print('== adaptive by trend strength: gain of struct TP4 over fixed 2R (mean R), 2025-26 / 2019-24')
for tf in SS:
    a,s=RES[tf,'A fixed 2R'],RES[tf,'struct TP4']; sep=ctx(B[tf],'H1','sep')[SS[tf]['j']]; g=(s.R-a.R)
    print(tf,{f'{lo}-{hi}':(round(g[(sep>=lo)&(sep<hi)&(a.year>=2025)].mean(),3),round(g[(sep>=lo)&(sep<hi)&(a.year<2025)].mean(),3)) for lo,hi in((0,1),(1,2),(2,4),(4,99))})
PR={'H1':0,'M15':1,'M5':2}
def port(ex,tfs,y0,y1,cap=2,usd=None):
    f=[]
    for tf in tfs:
        d=RES[tf,ex if isinstance(ex,str) else ex[tf]].copy(); d['tf']=tf; f.append(d)
    d=pd.concat(f); d=d[(d.year>=y0)&(d.year<=y1)]; d['p']=d.tf.map(PR); d=d.sort_values(['e','p'],kind='stable')
    op=[];keep=[];eq=usd or 0; pk=eq; mdd=0; skip=0; pend=[]
    for i,(e,x,st,R,tf) in enumerate(zip(d.e.values,d.x.values,d.stop.values,d.R.values,d.tf.values)):
        done=[q for q in op if q[0]<e]; op=[q for q in op if q[0]>=e]
        if usd:
            for q in sorted(done): eq+=q[1]; pk=max(pk,eq); mdd=max(mdd,1-eq/pk)
        if len(op)>=cap: continue
        if usd:
            rk=st+SPR+.1
            if rk>eq*.15 or rk+sum(q[2] for q in op)>eq*.20: skip+=1; continue
        op.append((x,R*(st+SPR+.2),st+SPR+.1)); keep.append(i)
    k=d.iloc[keep].sort_values('x'); 
    if usd: 
        for q in op: eq+=q[1]
        return k,round(eq),round(mdd*100),skip
    return k
if __name__=='__main__':
    for y0,y1 in((2025,2026),(2026,2026),(2019,2024)):
        print(f'\n== robot portfolio {y0}-{y1}, cap 2, spread .51')
        for tfs in(('H1','M15','M5'),('H1','M15')):
            for ex in EX:
                k=port(ex,tfs,y0,y1); m=met(k); mo=(k.t.max()-k.t.min())/1440/30.4; print('+'.join(tfs).ljust(9),ex.ljust(15),{a:float(m[a]) for a in('n','win','pf','exp','se','tot','dd','strk')},'per month',round(m['n']/mo))
    print('\n== $147 account, 0.01 lot always, gateway caps 15%/20%, start Jan 2026 .. 13 Nov 2026')
    for tfs in(('H1','M15','M5'),('H1','M15')):
        for ex in EX:
            k,eq,dd,sk=port(ex,tfs,2026,2026,usd=147.); print('+'.join(tfs).ljust(9),ex.ljust(15),'trades',len(k),'end $',eq,'maxDD%',dd,'skipped by risk cap',sk,dict(k.tf.value_counts()))
    print('\n== half-year view (R) all 3 TFs'); 
    for ex in EX:
        k=port(ex,('H1','M15','M5'),2023,2026); h=pd.to_datetime(k.t*60,unit='s'); print(ex.ljust(15),k.groupby([h.dt.year,(h.dt.month-1)//6+1]).R.sum().round(0).to_dict())
    rng=np.random.default_rng(7)
    print('\n== block bootstrap 2025-26 all TFs: diff vs LIVE per trade & P(total>LIVE)')
    def boot(r,n=4000,b=20):
        m=len(r); s=rng.integers(0,m-b,(n,m//b)); cs=np.r_[0,np.cumsum(r)]; return (cs[s+b]-cs[s]).sum(1)
    base=boot(port('LIVE now',('H1','M15','M5'),2025,2026).R.values)
    for ex in EX:
        t=boot(port(ex,('H1','M15','M5'),2025,2026).R.values); print(ex.ljust(15),'total R 5/50/95%:',np.percentile(t,[5,50,95]).round(0),'P(<0)',round((t<0).mean(),3),'P(beats LIVE)',round((t>base).mean(),3))
