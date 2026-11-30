"""Test the comparison step (src/06_compare_to_paper.py) without any real data.

It builds fake outputs whose values are the paper's own reported numbers, in a temporary copy of the repo,
and checks that (a) every quantity is reported EXACT and (b) a deliberately wrong coefficient is flagged MISMATCH.
This tests the plumbing between result files and reference/paper_targets.csv, not any estimate.

    python tests/test_compare_plumbing.py
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = pd.read_csv(ROOT / "reference" / "paper_targets.csv").set_index("id").paper_value


def build(tmp, wrong=False):
    (tmp / "results").mkdir(parents=True); (tmp / "data" / "processed").mkdir(parents=True)
    shutil.copytree(ROOT / "src", tmp / "src"); shutil.copytree(ROOT / "reference", tmp / "reference")
    # results.csv
    keys = ["primary", "S1", "S2", "S3", "S4", "S6_same", "S6_lead", "S7", "S8", "S9a", "S9b", "S10"]
    rows = []
    for k in keys:
        row = {"key": "PRIMARY" if k == "primary" else k}
        for col in ["b", "se", "t", "p_one_sided", "ci_lo", "ci_hi", "pct_per_10GW", "wcb_p_one", "wcb_p_two", "se_day_cluster", "N", "days", "G"]:
            if f"{k}.{col}" in T.index: row[col] = T[f"{k}.{col}"]
        rows.append(row)
    R = pd.DataFrame(rows)
    if wrong: R.loc[R.key == "S1", "b"] = -0.0300      # corrupt one coefficient
    R.to_csv(tmp / "results" / "results.csv", index=False)
    pd.DataFrame({"hour": range(24), "b": [0.0] * 24}).assign(b=lambda d: np.where(d.hour == 7, T["S5.peak_b"], -0.001)).to_csv(tmp / "results" / "results_by_hour.csv", index=False)
    pd.DataFrame([{"key": k.split(".")[1], "mde80": v} for k, v in T.items() if k.startswith("power.")]).to_csv(tmp / "results" / "power.csv", index=False)
    # panel with the reported descriptive statistics
    nd_s, nd_h = int(T["panel.days_scada"]), int(T["panel.days_hourly"]); n = (nd_s + nd_h) * 24
    days = pd.date_range("2022-04-01", periods=nd_s + nd_h)
    X = pd.DataFrame({"dt": np.repeat(days, 24), "h": np.tile(np.arange(24), nd_s + nd_h)})
    X["src"] = np.where(X.dt < days[nd_s], "scada", "hourly")
    X["capblk"] = False; X.loc[: int(round(T["panel.capped_share"] * n)) - 1, "capblk"] = True
    X["mean"] = T["panel.mean_price"]
    X["solar"] = T["panel.solar_mean"]; X.loc[0, "solar"] = T["panel.solar_max"]; X.loc[1, "solar"] = 2 * T["panel.solar_mean"] - T["panel.solar_max"]
    X.to_csv(tmp / "data" / "processed" / "panel_hourly.csv", index=False)


def run(tmp):
    env = dict(os.environ, SOLAR_MODE="paper")   # the comparison step only runs in paper mode, whatever the caller set
    return subprocess.run([sys.executable, str(tmp / "src" / "06_compare_to_paper.py")], cwd=tmp, capture_output=True, text=True, env=env)


ok = True
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d) / "good"; build(tmp); r = run(tmp)
    rep = (tmp / "results" / "reproduction_report.md").read_text()
    n_exact = rep.count("| EXACT |"); n_all = len(T)
    good = r.returncode == 0 and n_exact == n_all
    print(("PASS  " if good else "FAIL  ") + f"perfect outputs -> {n_exact}/{n_all} EXACT, exit code {r.returncode}")
    if not good: print(r.stdout[-1500:], r.stderr[-1500:]); ok = False
    tmp = Path(d) / "bad"; build(tmp, wrong=True); r = run(tmp)
    rep = (tmp / "results" / "reproduction_report.md").read_text()
    bad = r.returncode == 1 and "| MISMATCH |" in rep and rep.count("| MISMATCH |") == 1
    print(("PASS  " if bad else "FAIL  ") + f"corrupted S1 coefficient -> flagged MISMATCH exactly once, exit code {r.returncode}")
    if not bad: print(r.stdout[-1500:], r.stderr[-1500:]); ok = False
sys.exit(0 if ok else 1)
