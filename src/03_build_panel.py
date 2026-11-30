"""Step 3. Build the hourly analysis panel (one row per day and hour) with the pre-specified cleaning rules.

Port of 14_panel.py (archive/original_scripts_2026-11-11/); logic unchanged, paths and dates read from config.
No regression is run here.

Rules fixed in the analysis plan:
  1. SCADA 15-min blocks with demand < 70% of that day's median (incl. exact zeros) are set missing;
     an hour is kept if at least 2 of its 4 blocks are valid.
  2. Days whose solar energy differs from the POSOCO daily total by more than 20% are dropped.
  3. Days need all 24 valid hours.
Output: data/processed/panel_hourly.csv  (contains IEX prices: do NOT publish, see data/README.md)
"""
import numpy as np, pandas as pd
import config as CF
from common import start_log, load_iex, load_posoco, need

start_log("03_build_panel")
S, E = CF.SAMPLE_START, CF.SAMPLE_END

u = load_iex()
u = u[(u.dt >= S) & (u.dt <= E)].copy(); u['h'] = u.block.str.slice(0, 2).astype(int)
cnt = u.groupby('dt').size(); alld = pd.date_range(S, E)
print("IEX days present", len(cnt), "of", len(alld), "| missing:", [str(x.date()) for x in alld.difference(cnt.index)][:5], "| days !=96:", int((cnt != 96).sum()))
# cap per month: month max if it occurs in >=20 blocks, else none
u['ym'] = u.dt.dt.to_period('M'); mx = u.groupby('ym').mcp.transform('max'); nmx = (u.mcp == mx).groupby(u.ym).transform('sum')
u['capval'] = np.where(nmx >= 20, mx, np.inf); u['atcap'] = u.mcp >= u.capval - 0.5
cm = u.groupby('ym').agg(max_mcp=('mcp', 'max'), blocks_at_max=('mcp', lambda s: int((s == s.max()).sum())), share_at_cap=('atcap', 'mean'))
print("cap table (first 24 months):"); print(cm.head(24).round(3).to_string())
P = u.groupby(['dt', 'h']).agg(mean=('mcp', 'mean'), capblk=('atcap', 'max')).reset_index(); P['lp'] = np.log(P['mean'])

# --- SCADA hourly (rules 1 and 3)
need(CF.INTERIM / "scada_15min_all.csv", "scada_15min_all.csv", "Run steps 1 and 2 first.")
B = pd.read_csv(CF.INTERIM / 'scada_15min_all.csv', parse_dates=['blk']).set_index('blk').sort_index()
day = B.index.floor('D'); med = B.groupby(day).demand.transform('median'); bad = (B.demand < 0.7 * med)
for c in ['solar_clip', 'wind', 'demand']: B.loc[bad, c] = np.nan
B['dt'] = day; B['h'] = B.index.hour
G = B.groupby(['dt', 'h']).agg(solar=('solar_clip', 'mean'), wind=('wind', 'mean'), dem=('demand', 'mean'), nv=('demand', 'count')).reset_index()
G = G[(G.nv >= 2)].drop(columns='nv'); G[['solar', 'wind', 'dem']] /= 1000; G['src'] = 'scada'
G = G[(G.dt >= S) & (G.dt <= CF.SCADA_END)]

# --- hourly workbook
H = pd.read_csv(CF.INTERIM / 'hourly_2024_2025.csv', parse_dates=['t']); H['dt'] = H.t.dt.floor('D'); H['h'] = H.t.dt.hour
H = pd.DataFrame({'dt': H.dt, 'h': H.h, 'solar': H.solar.clip(lower=0) / 1000, 'wind': H.wind / 1000, 'dem': H.demand / 1000, 'src': 'hourly'})
H = H[(H.dt >= CF.HOURLY_START) & (H.dt <= E)]
X = pd.concat([G, H]); X = X.merge(P, on=['dt', 'h'], how='inner')

# rule 3: need 24 valid hours; rule 2: daily solar energy vs POSOCO within 20%
n0 = X.dt.nunique(); X = X.groupby('dt').filter(lambda g: len(g) == 24); n1 = X.dt.nunique()
p = load_posoco()
ds = X.groupby('dt').solar.sum().to_frame('mu').join(pd.to_numeric(p['India: SolarGen'], errors='coerce')); ds['r'] = ds.mu / ds['India: SolarGen']
flag = ds.index[(ds.r < .8) | (ds.r > 1.2)]; X = X[~X.dt.isin(flag)]
print("days with any valid data", n0, "-> 24 valid hours", n1, "-> after >20%% solar flag %d (dropped %d: %s)" % (X.dt.nunique(), len(flag), [str(x.date()) for x in flag]))
print("by source:", X.groupby('src').dt.nunique().to_dict(), "| range", X.dt.min().date(), X.dt.max().date(), "| capped-hour share", round(X.capblk.mean(), 3))
print("daily solar ratio to POSOCO by source:", ds.join(X.groupby('dt').src.first()).groupby('src').r.median().round(3).to_dict())
X['ym'] = X.dt.dt.to_period('M').astype(str); X['wk'] = ((X.dt - X.dt.min()).dt.days // 7)
CF.PROCESSED.mkdir(parents=True, exist_ok=True)
X.to_csv(CF.PROCESSED / 'panel_hourly.csv', index=False); print("panel rows", len(X))
