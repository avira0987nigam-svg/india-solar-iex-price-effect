"""Run the whole pipeline on SYNTHETIC data and check that it recovers the known effect.

    python tests/run_smoke_test.py

Takes a few minutes. It never touches data/ or results/ (it works inside tests/synthetic_data and tests/demo_output).
Passing means the code runs end to end and the estimator is unbiased on data with a known answer.
It says nothing about India: the data are simulated.
"""
import os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
env = dict(os.environ, SOLAR_MODE="demo")
for d in ["tests/synthetic_data", "tests/demo_output"]:
    shutil.rmtree(ROOT / d, ignore_errors=True)
steps = ["tests/make_synthetic_raw.py", "src/01_scada_to_blocks.py", "src/02_build_intermediate.py",
         "src/03_build_panel.py", "src/04_power.py", "src/05_estimate.py", "tests/check_demo.py",
         "tests/test_compare_plumbing.py"]
for s in steps:
    print(f"\n===== {s}", flush=True)
    r = subprocess.run([sys.executable, str(ROOT / s)], env=env, cwd=ROOT)
    if r.returncode:
        sys.exit(f"Step failed: {s}")
