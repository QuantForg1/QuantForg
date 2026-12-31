from lab import *
PER={'19-22':(2019,2022),'23-24':(2023,2024),'2025':(2025,2025),'2026':(2026,2026)}
print('gross edge without any cost (SLIP still .10/side):')
for tf in('H1','M15','M5'):
    d=go(setup(tf),P(tf,spr=0.)); print(tf,{p:(round(d.R[(d.year>=a)&(d.year<=b)].mean(),3)) for p,(a,b) in PER.items()})
V={'A fixed 2R':{},
'B BE .5R':dict(be=.5),'B BE .75R':dict(be=.75),'B BE 1R':dict(be=1.),'B BE 1.25R':dict(be=1.25),'B BE 1.5R':dict(be=1.5),
'LIVE BE1+lock1.5>.5':dict(be=1.,lk=1.5),'lock1.5>.5 only':dict(lk=1.5),'lock1.5>.25':dict(lk=1.5,lkr=.25),
'C ATR2 @1R +TP':dict(mode=1,k=2),'C ATR3 @1R +TP':dict(mode=1,k=3),'C ATR3 @1R noTP':dict(mode=1,k=3,tp=0),'C ATR3 @1.5R noTP':dict(mode=1,k=3,tp=0,start=1.5),'C ATR4 @1R noTP':dict(mode=1,k=4,tp=0),'C ATR3 @1R TP4':dict(mode=1,k=3,tp=4),
'D struct @1R +TP':dict(mode=2),'D struct @1R noTP':dict(mode=2,tp=0),'D struct @1R TP4':dict(mode=2,tp=4),
'Chand22x3 @1R +TP':dict(mode=3),'Chand22x3 @1R noTP':dict(mode=3,tp=0),
'E BE1+ATR3 noTP':dict(be=1.,mode=1,k=3,tp=0),'F BE1+struct TP4':dict(be=1.,mode=2,tp=4),
'G hybrid @1R noTP':dict(mode=4,k=3,tp=0),'G hybrid @1R +TP':dict(mode=4,k=3),'G BE1.25+hybrid TP4':dict(be=1.25,mode=4,k=3,tp=4),
'H part50@1R':dict(pt=1.),'H part50@1R+BE1':dict(pt=1.,be=1.),'H part50@1R+ATR3 noTP':dict(pt=1.,mode=1,k=3,tp=0),
'TP3 fixed':dict(tp=3.),'TP1.5 fixed':dict(tp=1.5),'reversal exit':dict(rev=1),'reversal+lock':dict(rev=1,lk=1.5)}
out=[]
for tf in('H1','M15','M5'):
    S=setup(tf); base=go(S,P(tf)); 
    for n,kw in V.items():
        d=go(S,P(tf,**kw)); r=dict(tf=tf,v=n)
        for p,(a,b) in PER.items():
            m=((d.year>=a)&(d.year<=b)).values; r[p]=round(d.R[m].mean(),3); x=(d.R-base.R)[m]; r['z'+p]=round(x.mean()/(x.std()/m.sum()**.5+1e-9),1)
        q=nonoverlap(d[d.year>=2025],2); k=met(q); r.update(n=k['n'],win=k['win'],pf=k['pf'],tot=k['tot'],dd=k['dd'],strk=k['strk']); out.append(r)
pd.set_option('display.width',250); pd.set_option('display.max_rows',200)
o=pd.DataFrame(out); o.to_pickle('exits.pkl')
for tf in('H1','M15','M5'): print('\n',tf,'mean R per trade by period | z = paired diff vs A | portfolio 2025-26 cap 2, XM spread .51'); print(o[o.tf==tf].drop(columns='tf').to_string(index=False))
