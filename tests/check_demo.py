"""Check the demo run against the KNOWN truth of the synthetic data (run by run_smoke_test.py)."""
import os, sys, json
from pathlib import Path
import pandas as pd

os.environ["SOLAR_MODE"] = "demo"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config as CF

T = json.loads((CF.DATA / "TRUTH.json").read_text())
R = pd.read_csv(CF.OUT / "results.csv").set_index("key")
X = pd.read_csv(CF.PROCESSED / "panel_hourly.csv", parse_dates=["dt"])
fails = []


def check(name, ok, detail):
    print(("PASS  " if ok else "FAIL  ") + name + " | " + detail)
    if not ok: fails.append(name)


# 1. panel rules: expected days removed, every kept day has 24 hours
days = set(X.dt.dt.strftime("%Y-%m-%d"))
check("panel keeps expected number of days", X.dt.nunique() == T["days_expected_in_panel"], f"{X.dt.nunique()} vs {T['days_expected_in_panel']}")
check("rule-violating days are removed", not (set(T["days_expected_dropped"]) & days), f"dropped {T['days_expected_dropped']}")
check("every kept day has 24 hours", (X.groupby("dt").size() == 24).all(), "")
check("both sources present", set(X.src) == {"scada", "hourly"}, str(sorted(set(X.src))))

# 2. estimator recovers the known effect
p = R.loc["PRIMARY"]; truth = T["beta_primary_expected"]
tol = max(3 * p.se, 0.0010)
check("primary coefficient near truth", abs(p.b - truth) <= tol and p.se < 0.003, f"b={p.b:.5f} se={p.se:.5f} truth~{truth:.5f} tol={tol:.5f}")
s8 = R.loc["S8"]
check("S8 (rescaled to POSOCO) near -0.010", abs(s8.b - T["beta_per_GW"]) <= max(3 * s8.se, 0.0010), f"b={s8.b:.5f} se={s8.se:.5f}")
lead = R.loc["S6_lead"]
check("placebo (next-day solar) near zero", abs(lead.b) <= 3 * lead.se, f"b={lead.b:.5f} se={lead.se:.5f}")
s2 = R.loc["S2"]
check("all 12 specification rows present", len(R) == 12, f"{len(R)} rows: {list(R.index)}")
check("S3 (15-min) near truth", abs(R.loc['S3'].b - truth) <= max(3 * R.loc['S3'].se, 0.0015), f"b={R.loc['S3'].b:.5f}")

print("\nSMOKE TEST", "PASSED" if not fails else f"FAILED ({len(fails)}): {fails}")
sys.exit(1 if fails else 0)
