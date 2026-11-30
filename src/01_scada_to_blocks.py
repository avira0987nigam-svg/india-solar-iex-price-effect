"""Step 1. Parse each monthly SCADA workbook into 15-minute block means.

Input : data/raw/scada/<Month>_<Year>.xlsx (5-minute readings to Sep 2022, 10-second readings from Oct 2022)
Output: data/interim/scada_blocks/<Month>_<Year>.csv  (one per workbook; resumable, finished files are skipped)

Re-implementation of the session script 11_scada_to_blocks.py (parsing logic unchanged).
Quirks of the public files that the file selection handles: a typo'd name ("Novemeber"), an extra
duplicate "March_2023_1.xlsx", and possible download-prefix hashes; duplicates by name keep the larger file.
"""
import argparse, datetime, glob, os, re, time
from multiprocessing import Pool
import numpy as np, pandas as pd, openpyxl
import config as CF

OUT = CF.INTERIM / "scada_blocks"
WANT = {'solar': 'ALL_IND_SOLAR|P', 'wind': 'ALL_INDIA_WIND|P', 'demand': 'NLDC_DEMAND|P',
        'hydro': 'TOTAL_NLDC_HYD|P', 'gas': 'TOTAL_NLDC_GAS|P', 'nuclear': 'TOTAL_NLDC_NPC|P',
        'thermal': 'TOTAL_THM_ONLY|P'}
NAME_RE = re.compile(r'(January|February|March|April|May|June|July|August|September|October|November|Novemeber|December)_20(21|22|23)\.xlsx$')


def key(f):
    return re.sub(r'^[0-9a-f]{8}-', '', os.path.basename(f))


def proc(f):
    k = key(f); outp = OUT / k.replace('.xlsx', '.csv')
    if outp.exists(): return k, 'skip (already done)'
    t0 = time.time()
    ws = openpyxl.load_workbook(f, read_only=True, data_only=True)['Sheet1']
    it = ws.iter_rows(values_only=True); next(it); h2 = list(next(it))
    idx = {n: i for i, n in enumerate(h2) if n}
    missing = [v for v in WANT.values() if v not in idx]
    if missing: raise SystemExit(f"{k}: expected columns not found: {missing}")
    cols = [idx[v] for v in WANT.values()]
    rows = [(r[0],) + tuple(r[c] for c in cols) for r in it if r and isinstance(r[0], datetime.datetime)]
    df = pd.DataFrame(rows, columns=['t'] + list(WANT))
    for c in WANT: df[c] = pd.to_numeric(df[c], errors='coerce')
    df['blk'] = df.t.dt.floor('15min'); df['solar_clip'] = df.solar.clip(lower=0)
    g = df.groupby('blk'); o = g[['solar', 'solar_clip'] + [c for c in WANT if c != 'solar']].mean()
    o['n_rows'] = g.size(); o['n_solar'] = g.solar.count(); o['n_demand'] = g.demand.count()
    dt = df.t.diff().dt.total_seconds().median()
    o['src'] = k; o.to_csv(outp)
    return k, '%d rows, median step %.0fs, %.0fs' % (len(df), dt, time.time() - t0)


def select_files():
    from common import need
    fs = [f for f in need(CF.RAW / "scada" / "*.xlsx", "SCADA workbooks",
                          "Download the monthly workbooks from the Mendeley dataset into data/raw/scada/.")
          if NAME_RE.search(key(f)) and not key(f).startswith('March_2023_1')]
    seen, uniq = set(), []
    for f in sorted(fs, key=lambda x: -os.path.getsize(x)):
        if key(f) in seen: continue
        seen.add(key(f)); uniq.append(f)
    return sorted(uniq, key=key)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--workers', type=int, default=2)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    uniq = select_files(); print(len(uniq), "SCADA workbooks selected", flush=True)
    with Pool(a.workers) as p:
        for k, msg in p.imap_unordered(proc, uniq): print(k, msg, flush=True)
