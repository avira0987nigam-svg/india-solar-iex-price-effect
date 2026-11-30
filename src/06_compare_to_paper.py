"""Step 6. Compare this run with the numbers reported in the paper.

Reads results/*.csv and the panel, compares each quantity in reference/paper_targets.csv, and writes
results/reproduction_report.md.

Status per row:
  EXACT     within rounding of the reported figure
  CLOSE     within the looser tolerance (expected for Monte Carlo quantities, or small input differences)
  MISMATCH  outside tolerance: investigate before publishing
  NOT RUN   the quantity could not be computed from this run
Exit code is 1 if any row is MISMATCH or NOT RUN.
"""
import sys
import numpy as np, pandas as pd
import config as CF
from common import start_log, need

if CF.MODE != "paper":
    raise SystemExit("The comparison to the paper only applies in MODE=paper (the demo uses synthetic data).")
start_log("06_compare_to_paper")
for f in ['results.csv', 'results_by_hour.csv', 'power.csv']:
    need(CF.OUT / f, f, "Run steps 4 and 5 first.")
T = pd.read_csv(CF.ROOT / 'reference' / 'paper_targets.csv')
R = pd.read_csv(CF.OUT / 'results.csv'); H5 = pd.read_csv(CF.OUT / 'results_by_hour.csv'); Pw = pd.read_csv(CF.OUT / 'power.csv')
X = pd.read_csv(CF.PROCESSED / 'panel_hourly.csv', parse_dates=['dt'])

M = {}
for _, r in R.iterrows():
    k = 'primary' if r['key'] == 'PRIMARY' else r['key']      # 05_estimate.py labels the primary row PRIMARY
    for col in ['b', 'se', 't', 'p_one_sided', 'ci_lo', 'ci_hi', 'pct_per_10GW', 'wcb_p_one', 'wcb_p_two', 'se_day_cluster', 'N', 'days', 'G']:
        if col in r.index and pd.notna(r[col]): M[f"{k}.{col}"] = float(r[col])
M['S5.peak_hour'] = float(H5.loc[H5.b.idxmin(), 'hour']); M['S5.peak_b'] = float(H5.b.min())
for _, r in Pw.iterrows(): M[f"power.{r['key']}"] = float(r['mde80'])
M.update({'panel.days': X.dt.nunique(), 'panel.hours': len(X), 'panel.capped_share': float(X.capblk.mean()),
          'panel.mean_price': float(X['mean'].mean()), 'panel.solar_mean': float(X.solar.mean()), 'panel.solar_max': float(X.solar.max()),
          'panel.days_scada': X[X.src == 'scada'].dt.nunique(), 'panel.days_hourly': X[X.src == 'hourly'].dt.nunique()})

out = []
for _, t in T.iterrows():
    m = M.get(t['id'])
    if m is None: status, diff = 'NOT RUN', np.nan
    else:
        diff = m - t.paper_value; d = abs(diff)
        status = 'EXACT' if d <= t.tol_exact + 1e-12 else ('CLOSE' if d <= t.tol_close + 1e-12 else 'MISMATCH')
    out.append(dict(id=t['id'], quantity=t.quantity, paper=t.paper_value, reproduced=m, diff=diff, status=status))
D = pd.DataFrame(out)
cnt = D.status.value_counts().to_dict()


def fmt(v):
    return '' if pd.isna(v) else (f"{v:.4f}".rstrip('0').rstrip('.') or '0')


lines = ["# Reproduction report", "",
         f"Quantities checked: {len(D)} | EXACT {cnt.get('EXACT', 0)} | CLOSE {cnt.get('CLOSE', 0)} | MISMATCH {cnt.get('MISMATCH', 0)} | NOT RUN {cnt.get('NOT RUN', 0)}", "",
         "| Quantity | Paper | Reproduced | Difference | Status |", "|---|---:|---:|---:|---|"]
for _, r in D.iterrows():
    lines.append(f"| {r.quantity} (`{r['id']}`) | {fmt(r.paper)} | {fmt(r.reproduced)} | {fmt(r['diff'])} | {r.status} |")
(CF.OUT / 'reproduction_report.md').write_text("\n".join(lines) + "\n", encoding='utf-8')
print("\n".join(lines[:3])); print()
bad = D[D.status.isin(['MISMATCH', 'NOT RUN'])]
print(bad.to_string(index=False) if len(bad) else "All checked quantities reproduce.")
sys.exit(1 if len(bad) else 0)
