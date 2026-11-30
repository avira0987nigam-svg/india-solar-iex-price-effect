"""Generate SYNTHETIC raw input files in the exact formats of the real downloads.

Purpose: a smoke test of the whole pipeline (parsers, cleaning rules, estimator) with a KNOWN true effect.
Nothing here is real data and nothing produced from it is evidence about India's electricity market.

Writes (under tests/synthetic_data/raw/): IEX monthly snapshot workbooks, SCADA monthly workbooks (5-minute),
one hourly workbook (sheet 'Report'), and POSOCO_data.csv. Also TRUTH.json with the true coefficient and the
days that the cleaning rules should remove.
"""
import json, datetime, os, sys
from pathlib import Path
import numpy as np, pandas as pd, openpyxl

os.environ["SOLAR_MODE"] = "demo"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config as CF

rng = np.random.default_rng(7)
BETA = -0.010            # true effect: log points of price per GW of solar
SCADA_SCALE, HOURLY_SCALE = 0.96, 0.98   # reported solar vs "true" solar (as in the real files vs POSOCO)
D = pd.date_range(CF.SAMPLE_START, CF.SAMPLE_END)
nd = len(D); h = np.arange(24)

# --- "true" hourly series (GW)
bell = np.clip(np.cos((h + 0.5 - 12.5) / 6.5 * np.pi / 2), 0, None) ** 1.3
cap = np.linspace(60, 80, nd)[:, None]
cday = rng.uniform(0.55, 1.0, size=(nd, 1)); ehr = rng.normal(0, 0.10, size=(nd, 24))
solar = cap * bell[None, :] * np.clip(cday + ehr, 0, 1.1)
wind = np.clip(6 + 3 * rng.random((nd, 1)) + rng.normal(0, 0.8, (nd, 24)), 0.5, None)
dshape = 0.6 * np.exp(-((h - 14) / 4) ** 2) + 0.9 * np.exp(-((h - 21) / 2.5) ** 2) - 0.5 * np.exp(-((h - 4) / 3) ** 2)
dem = 140 + 25 * dshape[None, :] + 8 * rng.normal(size=(nd, 1)) + rng.normal(0, 1.5, (nd, 24))

# --- prices: log price = const + day effect + hour shape + BETA*solar + 0.004*(demand-150) + noise; capped at the monthly ceiling
hshape = np.where(h >= 18, 0.9, np.where(h <= 5, 0.5, 0.0))
lp = np.log(5000) + rng.normal(0, 0.15, (nd, 1)) + hshape[None, :] + BETA * solar + 0.004 * (dem - 150) + rng.normal(0, 0.05, (nd, 24))
ceiling = np.where(D < pd.Timestamp("2022-05-01"), 20000.0, 12000.0)[:, None, None]
blk = np.exp(lp)[:, :, None] * np.exp(rng.normal(0, 0.02, (nd, 24, 4)))
blk = np.minimum(blk, ceiling)

raw = CF.RAW
for sub in ["iex", "scada", "hourly", "posoco"]: (raw / sub).mkdir(parents=True, exist_ok=True)

# --- IEX monthly workbooks
for ym, idx in pd.Series(range(nd), index=D).groupby(D.to_period("M")):
    wb = openpyxl.Workbook(write_only=True); ws = wb.create_sheet("Sheet1")
    ws.append(["Day Ahead Market snapshot (SYNTHETIC TEST DATA)"])
    ws.append(["Date", "Hour", "Time Block", "Purchase Bid (MW)", "Sell Bid (MW)", "MCV (MW)", "Final Scheduled Volume (MW)", "MCP (Rs/MWh)"])
    for i in idx.values:
        for hh in range(24):
            for q in range(4):
                a = f"{hh:02d}:{q*15:02d}"; e = f"{(hh*60+q*15+15)//60:02d}:{(q*15+15)%60:02d}"
                ws.append([D[i].strftime("%d-%m-%Y"), hh + 1, f"{a} - {e}", 5000.0, 5000.0, 4000.0, 4000.0, float(round(blk[i, hh, q], 2))])
    wb.save(raw / "iex" / f"DAM_Market_Snapshot_{ym}.xlsx")

# --- SCADA monthly workbooks (5-minute readings)
scada_days = [i for i in range(nd) if D[i] <= CF.SCADA_END]
zero8 = {20}                 # a day whose 08:00 hour loses 3 of 4 blocks -> day dropped (rule 3)
zero_short = {21, 22}        # blocks set missing but hour kept (rule 1)
for ym, idx in pd.Series(scada_days, index=D[scada_days]).groupby(D[scada_days].to_period("M")):
    name = ym.strftime("%B_%Y") + ".xlsx"
    if ym.month == 5: name = "a1b2c3d4-" + name   # download-prefix hash, handled by the loader
    wb = openpyxl.Workbook(write_only=True); ws = wb.create_sheet("Sheet1")
    ws.append(["SYNTHETIC SCADA export"])
    ws.append(["Time", "ALL_IND_SOLAR|P", "ALL_INDIA_WIND|P", "NLDC_DEMAND|P", "TOTAL_NLDC_HYD|P", "TOTAL_NLDC_GAS|P", "TOTAL_NLDC_NPC|P", "TOTAL_THM_ONLY|P"])
    for i in idx.values:
        for k in range(288):
            hh = k // 12; t = D[i].to_pydatetime() + datetime.timedelta(minutes=5 * k)
            # small positive night-time readings, as in the real files (avoids an all-zero regressor in check S5)
            s = (solar[i, hh] * 1000 * SCADA_SCALE * (1 + rng.normal(0, 0.01)) if solar[i, hh] > 0 else 0.0) + abs(rng.normal(0, 40))
            d_ = dem[i, hh] * 1000 * (1 + rng.normal(0, 0.003))
            if i in zero8 and 100 <= k <= 105: d_ = 0.0
            if i in zero_short and 100 <= k <= 102: d_ = 0.0
            ws.append([t, float(s), float(wind[i, hh] * 1000), float(d_), 9000.0, 3000.0, 4000.0, 100000.0])
    wb.save(raw / "scada" / name)

# --- hourly workbook (sheet 'Report', hour-beginning timestamps, MW)
hourly_days = [i for i in range(nd) if D[i] >= CF.HOURLY_START]
wb = openpyxl.Workbook(write_only=True); ws = wb.create_sheet("Report")
ws.append(["Date Time", "Demand", "Wind", "Solar", "Total"])
missing_hours_day = 250
for i in hourly_days:
    for hh in range(24):
        if i == missing_hours_day and hh in (10, 11): continue
        ws.append([(D[i] + pd.Timedelta(hours=hh)).strftime("%d-%m-%Y %H:%M:%S"), float(dem[i, hh] * 1000), float(wind[i, hh] * 1000),
                   float(solar[i, hh] * 1000 * HOURLY_SCALE + abs(rng.normal(0, 40))), float(dem[i, hh] * 1000)])
ws.append(["Sum", 0, 0, 0, 0])
wb.save(raw / "hourly" / "Hourly_demo_file.xlsx")

# --- POSOCO daily file (MU = GWh per day)
flag_days = {40: 1.4, 41: 1.4, 230: 0.6}
rows = []
for i in range(nd):
    s_mu = solar[i].sum() * flag_days.get(i, 1.0)
    rows.append({"yyyymmdd": int(D[i].strftime("%Y%m%d")), "India: SolarGen": s_mu, "India: WindGen": wind[i].sum(),
                 "India: EnergyMet": dem[i].sum(), "India: MaximumDemand": dem[i].max(), "India: DemandMet": dem[i].mean()})
P = pd.DataFrame(rows); P.loc[len(P)] = [np.nan] * P.shape[1]    # junk row, must be ignored
P.to_csv(raw / "posoco" / "POSOCO_data.csv", index=False)

dropped = [20, 40, 41, 230, missing_hours_day]
truth = dict(beta_per_GW=BETA, scada_scale=SCADA_SCALE, hourly_scale=HOURLY_SCALE,
             beta_primary_expected=BETA / ((SCADA_SCALE * 183 + HOURLY_SCALE * 92) / 275),
             days_total=nd, days_expected_in_panel=nd - len(dropped),
             days_expected_dropped=[str(D[i].date()) for i in dropped])
(CF.DATA / "TRUTH.json").write_text(json.dumps(truth, indent=2))
print("synthetic raw files written to", raw); print(json.dumps(truth, indent=2))
