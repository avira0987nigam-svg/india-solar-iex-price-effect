"""Step 4. Pre-estimation power check (minimum detectable effect at 80% power, 5% two-sided).

Port of 15_power_pooled.py. Computes NO solar coefficient: only the standard error implied by the design.
Rule fixed in the analysis plan: pooled MDE > 0.012 per GW => the design is uninformative.
Output: results/power.csv
"""
import numpy as np, pandas as pd
from scipy.stats import t as tdist
import config as CF
from hfe import absorb, resid_ctrl
from common import start_log, need

start_log("04_power")
need(CF.PROCESSED / "panel_hourly.csv", "panel_hourly.csv", "Run step 3 first.")
X = pd.read_csv(CF.PROCESSED / 'panel_hourly.csv', parse_dates=['dt']); X['hym'] = X.ym + '_' + X.h.astype(str)
rows = []


def mde(d, controls, label, key):
    d = d.reset_index(drop=True)
    cols = ['lp', 'solar'] + controls; A = absorb(d[cols].values, d.dt.astype(str).values, d.hym.values)
    y = A[:, 0]; x = A[:, 1]; C = A[:, 2:] if controls else None
    yt, xt = resid_ctrl(y, x, C); sxx = xt @ xt
    g = pd.Series(xt * yt).groupby(d.wk.values).sum().values; G = len(g); se = np.sqrt((g ** 2).sum() * G / (G - 1)) / sxx
    m = (tdist.ppf(0.975, G - 1) + 0.8416) * se
    print("%-40s days %4d obs %6d weeks %3d | sd(x~)=%.2f GW sd(y~)=%.3f | SE=%.4f | MDE80=%.4f per GW (%.1f%% per +10 GW)" % (label, d.dt.nunique(), len(d), G, xt.std(), yt.std(), se, m, 100 * (np.exp(10 * m) - 1)))
    rows.append(dict(key=key, label=label, days=d.dt.nunique(), obs=len(d), weeks=G, se=se, mde80=m, pct_per_10GW=100 * (np.exp(10 * m) - 1)))
    return m


m = mde(X, ['dem', 'wind'], 'POOLED all 24h, day FE, demand+wind', 'pooled')
mde(X, [], 'pooled, no controls', 'nocontrols')
mde(X[(X.h >= 8) & (X.h < 16)], ['dem', 'wind'], 'pooled daytime 8-15h', 'daytime')
mde(X[~X.capblk], ['dem', 'wind'], 'pooled drop capped hours', 'dropcap')
mde(X[X.src == 'scada'], ['dem', 'wind'], f'SCADA period only ({CF.SCADA_LABEL})', 'scada')
mde(X[X.src == 'hourly'], ['dem', 'wind'], f'hourly-file period only ({CF.HOURLY_LABEL})', 'hourly')
print("\nInformativeness rule (pooled MDE > 0.012 per GW => uninformative): %s (MDE %.4f)" % ("UNINFORMATIVE" if m > 0.012 else "informative", m))
CF.OUT.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(CF.OUT / 'power.csv', index=False)
