import pandas as pd,numpy as np
d=pd.read_pickle('raw.pkl')
x=d[(d.t>='2023-03-24')&(d.t<'2023-07-09')]; g=x.t.diff()>pd.Timedelta(hours=40); print(x[g].t.tolist())
# event check: mean 1-min range by hh:mm on first Fridays (NFP 8:30 NY)
d['srv']=d.t+pd.Timedelta(hours=7)
opens=x[g].t; off=opens[opens.dt.hour==19]
m=(d.t>=off.iloc[0])&(d.t<=off.iloc[-1]+pd.Timedelta(days=6))
d.loc[m,'srv']-=pd.Timedelta(hours=1)
u=d.srv.dt.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('America/New_York')
d['ny']=u; f=d[(u.dt.dayofweek==4)&(u.dt.day<=7)].copy(); f['r']=(f.h-f.l)/f.c*1e4
for y,k in f.groupby(f.ny.dt.year):
    s=k.groupby(k.ny.dt.strftime('%H:%M')).r.mean().sort_values(ascending=False); print(y,s.head(2).round(1).to_dict())
d=d.drop_duplicates('srv').sort_values('srv')
d['utc']=d.srv.dt.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
d=d.dropna(subset=['utc'])[['srv','utc','o','h','l','c']].reset_index(drop=True); d.to_pickle('m1.pkl'); print(len(d))
