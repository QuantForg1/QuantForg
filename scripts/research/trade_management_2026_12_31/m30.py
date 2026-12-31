import sim, lab
from lab import *
# M30: added as its own timeframe with the same rules
b=sim.bars(30); B['M30']=b; N=259
b['f']=ema_w(b['c'],50,N); b['s']=ema_w(b['c'],200,N); b['a']=atr(b,N); b['reg']=np.sign(b['f']-b['s']); b['sep']=abs(b['f']-b['s'])/b['a']
for n in (10,20,40,55):
    b[f'hi{n}']=pd.Series(b['h']).rolling(n).max().shift().to_numpy(); b[f'lo{n}']=pd.Series(b['l']).rolling(n).min().shift().to_numpy()
b['sl'],b['sh']=swing('M30'); b['hh22']=pd.Series(b['h']).rolling(22).max().to_numpy(); b['ll22']=pd.Series(b['l']).rolling(22).min().to_numpy()
def sig30(kind):
    up=(b['reg']>0)&(b['c']>b['hi20']); dn=(b['reg']<0)&(b['c']<b['lo20']); s=(up*1-dn*1)*(np.arange(len(up))>=2100)
    if kind=='raw': return s
    s=s*(ctx(b,'H4','reg')==s)
    if kind=='h4': return s
    vu=sum((b['c']>b[f'hi{n}']).astype(int) for n in(20,40,55))>=2; vd=sum((b['c']<b[f'lo{n}']).astype(int) for n in(20,40,55))>=2
    return s*np.where(s>0,vu,vd)*(ctx(b,'H1','reg')==s)
st=dict(mode=2,tp=4.,be=2.)
def PP(tf,**k): return P(tf if tf!='M30' else 'M15',**k)
def show(n,d):
    print(n.ljust(26),{y:(len(x),round(x.R.sum()),met(x).get('pf')) for y,x in (('19-22',d[d.year<=2022]),('23-24',d[(d.year>=2023)&(d.year<=2024)]),('2025',d[d.year==2025]),('2026',d[d.year==2026]))})
print('== single timeframe, structure plan: (n, R, PF)')
D={}
for tf in('H1','M15','M5'): D[tf]=go(setup(tf),PP(tf,**st)); show(tf,nonoverlap(D[tf],2))
for k in('raw','h4','full'): D['M30'+k]=go(setup('M30',s=sig30(k)),PP('M30',**st)); show('M30 '+k,nonoverlap(D['M30'+k],2))
PR={'H1':0,'M30full':1,'M30h4':1,'M30raw':1,'M15':2,'M5':3}
def port(tfs,y0,y1,cap=2,usd=None,lim=(.15,.20)):
    d=pd.concat([D[t].assign(tf=t,p=PR[t]) for t in tfs]); d=d[(d.year>=y0)&(d.year<=y1)].sort_values(['e','p'],kind='stable')
    op=[];keep=[];eq=usd or 0;pk=eq;dd=0;skip={}
    for i,(e,x,s,R,tf) in enumerate(zip(d.e.values,d.x.values,d.stop.values,d.R.values,d.tf.values)):
        if usd:
            for q in sorted(q for q in op if q[0]<e): eq+=q[1];pk=max(pk,eq);dd=max(dd,1-eq/pk)
        op=[q for q in op if q[0]>=e]
        if len(op)>=cap: continue
        if usd:
            rk=s+.61
            if rk>eq*lim[0] or rk+sum(q[2] for q in op)>eq*lim[1]: skip[tf]=skip.get(tf,0)+1; continue
        op.append((x,R*(s+.71),s+.61)); keep.append(i)
    return d.iloc[keep].sort_values('x'),eq,dd,skip
for y0,y1 in((2025,2026),(2025,2025),(2026,2026),(2019,2024)):
    print('\n== robot, max 2 positions',y0,y1)
    for tfs in(('H1','M15'),('H1','M30full','M15'),('H1','M30h4','M15'),('H1','M30full'),('H1','M15','M5'),('H1','M30full','M15','M5')):
        k=port(tfs,y0,y1)[0]; m=met(k); mo=(k.t.max()-k.t.min())/43776; print('+'.join(tfs).ljust(22),{a:float(m[a]) for a in('n','win','pf','exp','tot','dd','strk')},'per month',round(m['n']/mo))
print('\n== stops in $ (0.01 lot) by month end 2026'); 
for tf in('H1','M15','M30full','M5'):
    x=D[tf]; x=x[(x.year==2026)]; q=pd.to_datetime(x.t*60,unit='s'); print(tf,x.stop[q>='2026-09-01'].describe()[['count','min','50%','max']].round(1).to_dict())
print('\n== gaps between trades H1+M15 2026 (hours)'); k=port(('H1','M15'),2026,2026)[0].sort_values('t'); g=np.diff(k.t.values)/60; print(np.percentile(g,[25,50,75,90,95]).round(1))
print('\n== $147, six-month runs, H1+M15 by risk cap')
