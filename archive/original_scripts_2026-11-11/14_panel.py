# Builds the hourly panel for SPEC_v2 (2022-04-01..2025-05-31) with the cleaning rules fixed in the plan. No regression.
import openpyxl, pandas as pd, numpy as np, glob, os
S,E=pd.Timestamp('2022-04-01'),pd.Timestamp('2025-05-31')
fr=[]
for f in glob.glob("/mnt/user-data/uploads/*DAM_Market_Snapshot_*.xlsx"):
    ws=openpyxl.load_workbook(f,read_only=True,data_only=True).worksheets[0]
    rows=[r[:8] for r in ws.iter_rows(values_only=True)]
    hdr=[x for r in rows[:4] for x in r if x and 'Date' in str(x)]
    d=pd.DataFrame([r for r in rows if r[0] and isinstance(r[2],str) and ' - ' in r[2]],columns=['date','hour','block','buy','sell','mcv','sched','mcp'])
    d['mcp']=pd.to_numeric(d.mcp); d['dt']=pd.to_datetime(d.date,format='%d-%m-%Y'); d['src']=os.path.basename(f)
    if '_60.xlsx' in f: print("file 60 header:",hdr,"| days",d.dt.nunique(),"blocks",len(d),"null mcp",int(d.mcp.isna().sum()))
    fr.append(d)
u=pd.concat(fr).drop_duplicates(['dt','block']); u=u[(u.dt>=S)&(u.dt<=E)].copy(); u['h']=u.block.str.slice(0,2).astype(int)
cnt=u.groupby('dt').size(); alld=pd.date_range(S,E)
print("IEX days present",len(cnt),"of",len(alld),"| missing:",[str(x.date()) for x in alld.difference(cnt.index)][:5],"| days !=96:",int((cnt!=96).sum()))
# cap per month: month max if it occurs in >=20 blocks, else none
u['ym']=u.dt.dt.to_period('M'); mx=u.groupby('ym').mcp.transform('max'); nmx=(u.mcp==mx).groupby(u.ym).transform('sum')
u['capval']=np.where(nmx>=20,mx,np.inf); u['atcap']=u.mcp>=u.capval-0.5
cm=u.groupby('ym').agg(max_mcp=('mcp','max'),blocks_at_max=('mcp',lambda s:int((s==s.max()).sum())),share_at_cap=('atcap','mean')); print("cap table (first 24 months):"); print(cm.head(24).round(3).to_string())
P=u.groupby(['dt','h']).agg(mean=('mcp','mean'),capblk=('atcap','max')).reset_index(); P['lp']=np.log(P['mean'])
# --- SCADA hourly 2022-04..2023-12 with cleaning rules 1 and 3
B=pd.read_csv('out/scada_15min_all.csv',parse_dates=['blk']).set_index('blk').sort_index()
day=B.index.floor('D'); med=B.groupby(day).demand.transform('median'); bad=(B.demand<0.7*med)
for c in ['solar_clip','wind','demand']: B.loc[bad,c]=np.nan
B['dt']=day; B['h']=B.index.hour
G=B.groupby(['dt','h']).agg(solar=('solar_clip','mean'),wind=('wind','mean'),dem=('demand','mean'),nv=('demand','count')).reset_index()
G=G[(G.nv>=2)].drop(columns='nv'); G[['solar','wind','dem']]/=1000; G['src']='scada'
G=G[(G.dt>=S)&(G.dt<='2023-12-31')]
# --- hourly file 2024-01..2025-05
H=pd.read_csv('out/hourly_2024_2025.csv',parse_dates=['t']); H['dt']=H.t.dt.floor('D'); H['h']=H.t.dt.hour
H=pd.DataFrame({'dt':H.dt,'h':H.h,'solar':H.solar.clip(lower=0)/1000,'wind':H.wind/1000,'dem':H.demand/1000,'src':'hourly'}); H=H[(H.dt>='2024-01-01')&(H.dt<=E)]
X=pd.concat([G,H]); X=X.merge(P,on=['dt','h'],how='inner')
# rule 3: need 24 valid hours; rule 2: daily solar energy vs POSOCO within 20%
n0=X.dt.nunique(); X=X.groupby('dt').filter(lambda g:len(g)==24); n1=X.dt.nunique()
p=pd.read_csv("/mnt/user-data/uploads/fd0c3a6e-POSOCO_data.csv"); p['d']=pd.to_datetime(p['yyyymmdd'].astype('Int64').astype(str),format='%Y%m%d',errors='coerce'); p=p.dropna(subset=['d']).set_index('d').sort_index()
ds=X.groupby('dt').solar.sum().to_frame('mu').join(pd.to_numeric(p['India: SolarGen'],errors='coerce')); ds['r']=ds.mu/ds['India: SolarGen']
flag=ds.index[(ds.r<.8)|(ds.r>1.2)]; X=X[~X.dt.isin(flag)]
print("days with any valid data",n0,"-> 24 valid hours",n1,"-> after >20%% solar flag %d (dropped %d: %s)"%(X.dt.nunique(),len(flag),[str(x.date()) for x in flag]))
print("by source:",X.groupby('src').dt.nunique().to_dict(),"| range",X.dt.min().date(),X.dt.max().date(),"| capped-hour share",round(X.capblk.mean(),3))
print("daily solar ratio to POSOCO by source:",ds.join(X.groupby('dt').src.first()).groupby('src').r.median().round(3).to_dict())
X['ym']=X.dt.dt.to_period('M').astype(str); X['wk']=((X.dt-X.dt.min()).dt.days//7)
X.to_csv('out/panel_hourly_v2.csv',index=False); print("panel rows",len(X))
