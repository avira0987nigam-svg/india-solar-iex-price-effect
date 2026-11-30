# Power check on the pooled SPEC_v2 sample (same method as 13_power_hourly.py). Computes NO solar coefficient.
import sys; sys.path.insert(0,"/home/claude/solar")
import pandas as pd, numpy as np
from scipy.stats import t as tdist
from hfe import absorb, resid_ctrl
X=pd.read_csv('out/panel_hourly_v2.csv',parse_dates=['dt']); X['hym']=X.ym+'_'+X.h.astype(str)
def mde(d,controls,label):
    d=d.reset_index(drop=True)
    cols=['lp','solar']+controls; A=absorb(d[cols].values,d.dt.astype(str).values,d.hym.values)
    y=A[:,0]; x=A[:,1]; C=A[:,2:] if controls else None
    yt,xt=resid_ctrl(y,x,C); sxx=xt@xt
    g=pd.Series(xt*yt).groupby(d.wk.values).sum().values; G=len(g); se=np.sqrt((g**2).sum()*G/(G-1))/sxx
    m=(tdist.ppf(0.975,G-1)+0.8416)*se
    print("%-40s days %4d obs %6d weeks %3d | sd(x~)=%.2f GW sd(y~)=%.3f | SE=%.4f | MDE80=%.4f per GW (%.1f%% per +10 GW)"%(label,d.dt.nunique(),len(d),G,xt.std(),yt.std(),se,m,100*(np.exp(10*m)-1)))
    return m
m=mde(X,['dem','wind'],'POOLED all 24h, day FE, demand+wind')
mde(X,[],'pooled, no controls')
mde(X[(X.h>=8)&(X.h<16)],['dem','wind'],'pooled daytime 8-15h')
mde(X[~X.capblk],['dem','wind'],'pooled drop capped hours')
mde(X[X.src=='scada'],['dem','wind'],'SCADA period only (2022-04..2023-12)')
mde(X[X.src=='hourly'],['dem','wind'],'hourly-file period only (2024-01..2025-05)')
print("\nInformativeness rule (pooled MDE > 0.012 per GW => uninformative): %s (MDE %.4f)"%("UNINFORMATIVE" if m>0.012 else "informative",m))
