"""Run the full replication pipeline on the real data in data/raw/.

    python run_all.py                # all steps
    python run_all.py --skip-scada   # reuse data/interim/scada_blocks (step 1 is the slow one: large workbooks)

Steps: 01 SCADA workbooks -> 15-min blocks | 02 intermediate files | 03 hourly panel | 04 power check
       05 estimates (primary + S1-S10) | 06 comparison with the paper's reported numbers
Put the raw files in data/raw/ first (see data/README.md).
"""
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument("--skip-scada", action="store_true"); a = ap.parse_args()
steps = ["src/01_scada_to_blocks.py", "src/02_build_intermediate.py", "src/03_build_panel.py",
         "src/04_power.py", "src/05_estimate.py", "src/06_compare_to_paper.py"]
if a.skip_scada: steps = steps[1:]
for s in steps:
    print(f"\n===== {s}", flush=True)
    r = subprocess.run([sys.executable, str(ROOT / s)], cwd=ROOT)
    if r.returncode:
        sys.exit(f"Step failed: {s} (exit code {r.returncode})")
print("\nDone. See results/reproduction_report.md")
