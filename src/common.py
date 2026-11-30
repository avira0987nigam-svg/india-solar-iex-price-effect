"""Shared loaders and logging."""
import sys, glob
import pandas as pd, openpyxl
import config as CF


class _Tee:
    def __init__(self, *streams): self.streams = streams
    def write(self, x):
        for s in self.streams: s.write(x)
    def flush(self):
        for s in self.streams: s.flush()


def start_log(name):
    """Mirror stdout to results/logs/<name>.txt."""
    (CF.OUT / "logs").mkdir(parents=True, exist_ok=True)
    f = open(CF.OUT / "logs" / f"{name}.txt", "w", encoding="utf-8")
    sys.stdout = _Tee(sys.__stdout__, f)
    return f


def need(pattern, what, hint):
    files = sorted(glob.glob(str(pattern)))
    if not files:
        raise SystemExit(f"No {what} found at {pattern}\n{hint}\nSee data/README.md.")
    return files


def load_iex():
    """IEX day-ahead market snapshot files -> one row per 15-minute block (dt, block, mcp in Rs/MWh)."""
    files = need(CF.RAW / "iex" / "*.xlsx", "IEX files", "Download the monthly DAM market snapshot exports into data/raw/iex/.")
    fr = []
    for f in files:
        ws = openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0]
        rows = [r[:8] for r in ws.iter_rows(values_only=True)]
        d = pd.DataFrame([r for r in rows if len(r) > 2 and r[0] and isinstance(r[2], str) and ' - ' in r[2]],
                         columns=['date', 'hour', 'block', 'buy', 'sell', 'mcv', 'sched', 'mcp'])
        d['mcp'] = pd.to_numeric(d.mcp)
        d['dt'] = pd.to_datetime(d.date, format='%d-%m-%Y')
        fr.append(d)
    allb = pd.concat(fr)
    dup = allb[allb.duplicated(['dt', 'block'], keep=False)]
    if len(dup):
        n_conf = int((dup.groupby(['dt', 'block']).mcp.nunique(dropna=False) > 1).sum())
        if n_conf:
            print(f"WARNING: {n_conf} IEX blocks appear twice with different prices (the paper reports none).")
    return allb.drop_duplicates(['dt', 'block'])


def load_posoco():
    """Daily Grid-India (POSOCO) series compiled by R. Andrew. Used for the 20% solar sanity rule and check S8."""
    need(CF.RAW / "posoco" / "POSOCO_data.csv", "POSOCO_data.csv", "Download it from https://robbieandrew.github.io/india/data/POSOCO_data.csv")
    p = pd.read_csv(CF.RAW / "posoco" / "POSOCO_data.csv")
    p['d'] = pd.to_datetime(p['yyyymmdd'].astype('Int64').astype(str), format='%Y%m%d', errors='coerce')
    return p.dropna(subset=['d']).set_index('d').sort_index()
