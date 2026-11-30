"""Step 5. Primary estimate and the pre-specified secondary checks S1-S10.

Port of 16_hourly_estimate.py, the script behind the paper (its SHA-256, 10c7933d...acc84, is recorded in the
manuscript and matches archive/original_scripts_2026-11-11/16_hourly_estimate.py byte for byte).
The estimator, bootstrap and specifications are unchanged. Differences from the archived script:
paths and dates come from config.py; the IEX and POSOCO loaders are shared; a `key` column is added to
the results; the by-hour table and a session log are written to results/.

Model: log(hourly IEX price) = b * solar_GW + c1 * demand_GW + c2 * wind_GW + day FE + (hour x year-month) FE + e
Inference: week-clustered SE with t(G-1) critical values; restricted wild cluster bootstrap by week
           (Rademacher weights, N_BOOT draws; 9,999 in the paper).
"""
import platform, sys
import numpy as np, pandas as pd
import scipy, openpyxl
from scipy.stats import t as tdist
import config as CF
from hfe import absorb
from common import start_log, load_iex, load_posoco, need

start_log("05_estimate")
rng = np.random.default_rng(CF.SEED)
need(CF.PROCESSED / "panel_hourly.csv", "panel_hourly.csv", "Run step 3 first.")
X = pd.read_csv(CF.PROCESSED / 'panel_hourly.csv', parse_dates=['dt']); X['hym'] = X.ym + '_' + X.h.astype(str)


def est(d, xcols, controls, fe2='hym', outcome='lp', cluster='wk'):
    d = d.reset_index(drop=True); cols = [outcome] + xcols + controls
    A = absorb(d[cols].values, d.dt.astype(str).values, d[fe2].values); k = len(xcols)
    y = A[:, 0]; Xm = A[:, 1:1 + k]; C = A[:, 1 + k:]
    if C.shape[1]:
        W = np.column_stack([Xm, C]); coef = np.linalg.lstsq(W, y, rcond=None)[0]; u = y - W @ coef; Xt = Xm - C @ np.linalg.lstsq(C, Xm, rcond=None)[0]
    else: coef = np.linalg.lstsq(Xm, y, rcond=None)[0]; u = y - Xm @ coef; Xt = Xm
    b = coef[:k]; Ai = np.linalg.inv(Xt.T @ Xt); gid = pd.factorize(d[cluster])[0]; G = gid.max() + 1
    S = np.zeros((G, k)); np.add.at(S, gid, Xt * u[:, None]); V = Ai @ (S.T @ S) @ Ai * G / (G - 1)
    return dict(b=b, se=np.sqrt(np.diag(V)), G=G, N=len(d), days=d.dt.nunique(), Xt=Xt, y=y, C=C, gid=gid)


rows = []


def rec(label, r, j=0, scale='GW', extra=None):
    b, se = r['b'][j], r['se'][j]; t = b / se; df = r['G'] - 1
    key = label.split()[0]
    if key == 'S6': key = 'S6_same' if j == 0 else 'S6_lead'
    row = dict(key=key, spec=label, N=r['N'], days=r['days'], G=r['G'], b=b, se=se, t=t, p_one_sided=tdist.cdf(t, df),
               ci_lo=b - tdist.ppf(.975, df) * se, ci_hi=b + tdist.ppf(.975, df) * se)
    if scale == 'GW': row['pct_per_10GW'] = 100 * (np.exp(10 * b) - 1)
    if extra: row.update(extra)
    rows.append(row); return row


# ---- PRIMARY
r = est(X, ['solar'], ['dem', 'wind']); t_obs = r['b'][0] / r['se'][0]
# wild cluster bootstrap (restricted, Rademacher) by week
Xt = r['Xt'][:, 0]; C = r['C']; y = r['y']; ur = y - C @ np.linalg.lstsq(C, y, rcond=None)[0]; gid = r['gid']; G = r['G']
Sx = np.zeros(G); np.add.at(Sx, gid, Xt * ur); Sxx = np.zeros(G); np.add.at(Sxx, gid, Xt ** 2); sxx = Xt @ Xt
w = rng.choice([-1., 1.], size=(CF.N_BOOT, G)); bs = (w @ Sx) / sxx; ss = w * Sx[None, :] - bs[:, None] * Sxx[None, :]; ses = np.sqrt(G / (G - 1) * (ss ** 2).sum(1)) / sxx; ts = bs / ses
prim = rec('PRIMARY all 24h, day FE + hour x year-month FE, demand+wind', r, extra=dict(wcb_p_one=(ts <= t_obs).mean(), wcb_p_two=(np.abs(ts) >= abs(t_obs)).mean()))
# day-clustered SE for reference
rd = est(X, ['solar'], ['dem', 'wind'], cluster='dt'); prim['se_day_cluster'] = rd['se'][0]
# ---- secondaries
rec('S1 daytime hours 8-15 only', est(X[(X.h >= 8) & (X.h < 16)], ['solar'], ['dem', 'wind']))
rec('S2 no demand control (wind kept)', est(X, ['solar'], ['wind']))
X['solar_share'] = 100 * X.solar / X.dem; rec('S4 solar as share of demand (pp)', est(X, ['solar_share'], ['dem', 'wind']), scale='pp')
# S5 hour-specific
for k in range(24): X['s%02d' % k] = np.where(X.h == k, X.solar, 0.)
r5 = est(X, ['s%02d' % k for k in range(24)], ['dem', 'wind'])
H5 = pd.DataFrame(dict(hour=range(24), b=r5['b'], se=r5['se'])); H5['t'] = H5.b / H5.se
CF.OUT.mkdir(parents=True, exist_ok=True); H5.to_csv(CF.OUT / 'results_by_hour.csv', index=False)
# S6 lead placebo
L = X[['dt', 'h', 'solar']].copy(); L['dt'] = L.dt - pd.Timedelta(days=1); L = L.rename(columns={'solar': 'solar_lead'})
XL = X.merge(L, on=['dt', 'h'], how='inner'); r6 = est(XL, ['solar', 'solar_lead'], ['dem', 'wind'])
rec('S6 lead placebo: coef on same-hour solar of day t (joint)', r6, 0); rec('S6 lead placebo: coef on same-hour solar of day t+1 (should be ~0)', r6, 1)
rec('S7 drop hours with any block at the month cap', est(X[~X.capblk], ['solar'], ['dem', 'wind']))
# S8 rescale solar so each day's total equals POSOCO India SolarGen
p = load_posoco()
mu = X.groupby('dt').solar.sum(); ratio = (pd.to_numeric(p['India: SolarGen'], errors='coerce').reindex(mu.index) / mu)
X['solar_resc'] = X.solar * X.dt.map(ratio); rec('S8 solar rescaled to POSOCO daily total', est(X, ['solar_resc'], ['dem', 'wind']))
rec(f'S9a SCADA period only ({CF.SCADA_LABEL})', est(X[X.src == 'scada'], ['solar'], ['dem', 'wind']))
rec(f'S9b hourly-file period only ({CF.HOURLY_LABEL})', est(X[X.src == 'hourly'], ['solar'], ['dem', 'wind']))
# S10 hourly-file timestamps shifted one hour (assume file is hour-ending): value at hour h+1 assigned to hour h
Hf = X[X.src == 'hourly'].copy(); Hf['t'] = Hf.dt + pd.to_timedelta(Hf.h, unit='h'); sh = Hf[['t', 'solar', 'wind', 'dem']].copy(); sh['t'] = sh.t - pd.Timedelta(hours=1)
Hs = Hf.drop(columns=['solar', 'wind', 'dem']).merge(sh, on='t', how='inner'); Hs = Hs.groupby('dt').filter(lambda g: len(g) == 24)
rec('S10 hourly-file timestamps shifted by one hour', est(Hs, ['solar'], ['dem', 'wind']))
# S3 15-minute blocks, SCADA period only
u = load_iex(); u = u[(u.dt >= CF.SAMPLE_START) & (u.dt <= CF.SCADA_END)].copy(); u['blk'] = u.block.str.slice(0, 2).astype(int) * 4 + u.block.str.slice(3, 5).astype(int) // 15
B = pd.read_csv(CF.INTERIM / 'scada_15min_all.csv', parse_dates=['blk']).set_index('blk').sort_index(); med = B.groupby(B.index.floor('D')).demand.transform('median'); bad = B.demand < 0.7 * med
B = B.loc[~bad, ['solar_clip', 'wind', 'demand']].dropna(); B['dt'] = B.index.floor('D'); B['blk'] = B.index.hour * 4 + B.index.minute // 15
Z = u[['dt', 'blk', 'mcp']].merge(B.reset_index(drop=True), on=['dt', 'blk']); Z = Z[Z.dt.isin(X[X.src == 'scada'].dt.unique())]
Z = Z.groupby('dt').filter(lambda g: len(g) == 96); Z['lp'] = np.log(Z.mcp); Z['solar'] = Z.solar_clip / 1000; Z['wind'] /= 1000; Z['dem'] = Z.demand / 1000
Z['ym'] = Z.dt.dt.to_period('M').astype(str); Z['hym'] = Z.ym + '_' + Z.blk.astype(str); Z['wk'] = ((Z.dt - CF.SAMPLE_START).dt.days // 7)
rec('S3 15-minute blocks (SCADA period only)', est(Z, ['solar'], ['dem', 'wind']))

R = pd.DataFrame(rows); R.to_csv(CF.OUT / 'results.csv', index=False)
pd.set_option('display.width', 270); pd.set_option('display.max_columns', 30); pd.set_option('display.float_format', lambda v: '%.4f' % v)
print(R.drop(columns='key').to_string(index=False)); print(); print("day-clustered SE for primary:", round(prim['se_day_cluster'], 5)); print(); print(H5.to_string(index=False))

with open(CF.OUT / 'session_info.txt', 'w') as f:
    f.write(f"mode: {CF.MODE}\nseed: {CF.SEED}\nbootstrap draws: {CF.N_BOOT}\nsample: {CF.SAMPLE_START.date()} to {CF.SAMPLE_END.date()}\n"
            f"python: {sys.version.split()[0]} ({platform.platform()})\nnumpy: {np.__version__}\npandas: {pd.__version__}\n"
            f"scipy: {scipy.__version__}\nopenpyxl: {openpyxl.__version__}\n")
