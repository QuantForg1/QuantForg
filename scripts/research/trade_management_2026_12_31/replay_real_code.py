# Drives the REAL TrendLiveExecutor.manage() minute by minute over real prices and compares with the research simulator.
import sys,os,logging; os.environ['PYTEST_CURRENT_TEST']='x'; sys.path[:0]=['/home/claude/quantforg','/home/claude/data']; os.chdir('/home/claude/data')
import structlog; structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.CRITICAL))
from lab import *; from decimal import Decimal as D; from types import SimpleNamespace as NS; from datetime import datetime,timedelta,UTC
from app.application.services import trend_live_executor as tle; from app.application.services.trend_trade_store import *
import app.domain.institutional_trading.trend_following.engine as eng
mode=sys.argv[1]; rng=np.random.default_rng(5); out=[]
for tf in('H1','M15','M5'):
    S=setup(tf); y=np.flatnonzero(YEAR[S['e']]>=2025); pick=np.sort(rng.choice(y,40,replace=False)); S={k:(v[pick] if isinstance(v,np.ndarray) else v) for k,v in S.items()}
    ref=go(S,P(tf,**(dict(mode=2,tp=4.,be=2.,cost=.10) if mode=='structure' else dict(be=1.,lk=1.5)))); b=B[tf]
    for q in range(40):
        e,s,st=S['e'][q],S['side'][q],S['stop'][q]; side='buy' if s>0 else 'sell'; ent=O[e]+(SPR if s>0 else 0)+s*SLIP; tpr=4 if mode=='structure' else 2
        pos=NS(ticket=1,side=side,open_price=D(str(ent)),stop_loss=D(str(round(ent-s*st,2))),take_profit=D(str(round(ent+s*st*tpr,2))),volume=D('0.01'),swap=D(0),profit=D(0))
        closed=[]
        class Br:
            def modify_sltp(self,**k): pos.stop_loss=k['stop_loss']; return NS(outcome='success')
            def close_position(self,**k): closed.append(1); return NS(outcome='success')
        J=[S['j'][q]]
        class Ad:
            def copy_rates_from_pos(self,*a):
                j=J[0]; return [NS(open_time=int(b['t'][x]),open=b['o'][x],high=b['h'][x],low=b['l'][x],close=b['c'][x]) for x in range(j-258,j+2)]
        ex=tle.TrendLiveExecutor(NS(guarded_manage=Br(),mt5_adapter=Ad(),user_id=1),store=TrendTradeStore(memory_only=True)); t0=datetime(2025,1,1,tzinfo=UTC)
        ex.store.claim(TrendTrade('k',tf,side,t0,'r',entry=pos.open_price,stop_loss=pos.stop_loss,take_profit=pos.take_profit,opened_at=t0)); ex.store.update('k',status='OPEN',order_ticket=1)
        i=e; risk=st+SPR+2*SLIP; R=None
        while i<len(O):
            sl,tp=float(pos.stop_loss),float(pos.take_profit)
            if s>0:
                if L[i]<=sl: R=(min(sl,O[i])-SLIP-ent)/risk;break
                if H[i]>=tp: R=(tp-SLIP-ent)/risk;break
                hi=H[i]
            else:
                if H[i]+SPR>=sl: R=(ent-max(sl,O[i]+SPR)-SLIP)/risk;break
                if L[i]+SPR<=tp: R=(ent-tp-SLIP)/risk;break
                if L[i]<=tp: R=(ent-tp-SPR-SLIP)/risk;break
            while J[0]+1<len(b['end']) and b['end'][J[0]+1]<=ts[i]+1: J[0]+=1
            n=t0+timedelta(minutes=int(ts[i]-ts[e]))
            ex.manage([pos],symbol='G',bid=D(str(round(C[i],3))),ask=D(str(round(C[i]+SPR,3))),digits=2,user_id=1,login=1,now=n)
            if closed: R=((C[i] if s>0 else ent)-(ent if s>0 else C[i]+SPR)-SLIP)/risk; break
            i+=1
        out.append((tf,ref.R[q],R,ref.why[q]))
d=pd.DataFrame(out,columns=['tf','sim','robot','why']); d['diff']=(d.robot-d.sim).abs()
print(mode,d.groupby('tf').agg(sim=('sim','mean'),robot=('robot','mean'),same=('diff',lambda x:(x<.05).mean())).round(3)); print(d[d['diff']>.05].head(8))
