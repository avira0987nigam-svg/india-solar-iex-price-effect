"""Step 2. Assemble the two intermediate files the panel is built from.

(a) data/interim/scada_15min_all.csv   all 15-minute SCADA blocks (from step 1)
(b) data/interim/hourly_2024_2025.csv  the hourly workbook (sheet 'Report'), cleaned

Re-implementation of the glue that produced out/scada_15min_all.csv and out/hourly_2024_2025.csv in the
session (12_scada_audit.py). Where one 15-minute block appears in two workbooks, the copy built from more
raw readings is kept.
"""
import glob
import numpy as np, pandas as pd, openpyxl
import config as CF
from common import start_log, need

start_log("02_build_intermediate")

# (a) SCADA blocks
files = need(CF.INTERIM / "scada_blocks" / "*.csv", "SCADA block files", "Run step 1 first: python src/01_scada_to_blocks.py")
B = pd.concat([pd.read_csv(f, parse_dates=['blk']) for f in files])
n_dup = int(B.blk.duplicated().sum())
B = B.sort_values(['blk', 'n_rows'], ascending=[True, False]).drop_duplicates('blk', keep='first').set_index('blk').sort_index()
per_day = B.groupby(B.index.floor('D')).size()
print(f"SCADA: {len(files)} monthly files, {len(B)} blocks, {B.index.min()} to {B.index.max()}")
print(f"       duplicate blocks resolved: {n_dup}; days with != 96 blocks: {int((per_day != 96).sum())}")
B.to_csv(CF.INTERIM / "scada_15min_all.csv")

# (b) hourly workbook
hf = need(CF.RAW / "hourly" / "*.xlsx", "hourly workbook", "Put the single hourly workbook (Jan 2024 - Jun 2025) in data/raw/hourly/.")
if len(hf) != 1: raise SystemExit(f"Expected exactly one workbook in data/raw/hourly/, found {len(hf)}")
ws = openpyxl.load_workbook(hf[0], read_only=True, data_only=True)['Report']
rows = [r[:5] for r in ws.iter_rows(values_only=True)]
H = pd.DataFrame(rows[1:], columns=['ts', 'demand', 'wind', 'solar', 'total'])
H = H[H.ts != 'Sum'].copy()
H['t'] = pd.to_datetime(H.ts, format='%d-%m-%Y %H:%M:%S', errors='coerce')
print("hourly file: unparseable timestamps", int(H.t.isna().sum()), "| duplicate timestamps", int(H.t.duplicated().sum()))
for c in ['demand', 'wind', 'solar', 'total']: H[c] = pd.to_numeric(H[c], errors='coerce')
H = H.dropna(subset=['t']).drop_duplicates('t').set_index('t').sort_index()
print(f"hourly file: {len(H)} hourly rows, {H.index.min()} to {H.index.max()}")
H.to_csv(CF.INTERIM / "hourly_2024_2025.csv")
