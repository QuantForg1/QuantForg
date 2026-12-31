from portfolio import *
print('== true break-even level: +spread+.05 (now) vs +0.15 (covers slippage), BE at 1R, mean R 2025 / 2026')
for tf in SS:
    print(tf,[(c,[round(go(SS[tf],P(tf,be=1.,lk=1.5,cost=c)).query('year==@y').R.mean(),3) for y in(2025,2026)]) for c in(.56,.15)])
print('\n== $ account from many start dates 2025-01..2026-08, 0.01 lot, gateway caps, run to 13 Nov 2026 or 6 months')

def acct(ex,tfs,start,usd,days=182):
    f=[]
    for tf in tfs: d=RES[tf,ex]; d=d.assign(p=PR[tf]); f.append(d)
    d=pd.concat(f); d=d[(d.t>=start)&(d.t<start+days*1440)].sort_values(['e','p'],kind='stable'); op=[];eq=usd;lo=usd;n=0
    for e,x,st,R in zip(d.e.values,d.x.values,d.stop.values,d.R.values):
        for q in sorted(q for q in op if q[0]<e): eq+=q[1]; lo=min(lo,eq)
        op=[q for q in op if q[0]>=e]
        if len(op)>=2: continue
        rk=st+.61
        if rk>eq*.15 or rk+sum(q[2] for q in op)>eq*.20: continue
        op.append((x,R*(st+.71),rk)); n+=1
    for q in op: eq+=q[1]
    return eq,min(lo,eq),n
st0=int(pd.Timestamp('2025-01-01').timestamp()/60); st1=int(pd.Timestamp('2026-05-14').timestamp()/60); starts=np.linspace(st0,st1,70).astype(int)
for usd in(147.,500.,1500.):
    for tfs in(('H1','M15','M5'),('H1','M15')):
        for ex in('LIVE now','struct TP4+BE2'):
            z=np.array([acct(ex,tfs,s,usd) for s in starts]); print(f'${usd:.0f}','+'.join(tfs).ljust(9),ex.ljust(15),'median end',round(np.median(z[:,0])),'| 10%',round(np.percentile(z[:,0],10)),'| lost half at some point',f'{100*(z[:,1]<usd/2).mean():.0f}%','| trades/6mo',round(np.median(z[:,2])))
print('\n== H1+M15 only: bootstrap');
rng=np.random.default_rng(3)
for ex in EX:
    r=port(ex,('H1','M15'),2025,2026).R.values; m=len(r);b=20;s=rng.integers(0,m-b,(4000,m//b));cs=np.r_[0,np.cumsum(r)];t=(cs[s+b]-cs[s]).sum(1); print(ex.ljust(15),np.percentile(t,[5,50,95]).round(0),'P<0',round((t<0).mean(),3))
print('\n== stress spread x2 + 1 min delay, H1+M15 mean R 2025/2026')
for ex,kw in EX.items(): print(ex.ljust(15),{tf:[round(go(SS[tf],P(tf,spr=1.02,delay=1,**kw)).query('year==@y').R.mean(),3) for y in(2025,2026)] for tf in SS})
print('\n== walk-forward: pick best exit on previous 12 months (all TF each), apply next quarter')
names=list(EX); Q=pd.period_range('2024Q1','2026Q4',freq='Q'); tot={n:0. for n in names}; wf=0.; pick=[]
K={n:port(n,('H1','M15'),2019,2026) for n in names}
for n in K: K[n]['d']=pd.to_datetime(K[n].t*60,unit='s')
for q in Q:
    a,b=q.start_time,q.end_time; tr={n:K[n][(K[n].d>=a-pd.DateOffset(months=12))&(K[n].d<a)].R.mean() for n in names}; best=max(tr,key=tr.get); x={n:K[n][(K[n].d>=a)&(K[n].d<=b)].R.sum() for n in names}; wf+=x[best]; pick.append((str(q),best,round(x[best],1)))
    for n in names: tot[n]+=x[n]
print('walk-forward total',round(wf,1),'| fixed choices',{k:round(v,1) for k,v in tot.items()}); print(pick)
