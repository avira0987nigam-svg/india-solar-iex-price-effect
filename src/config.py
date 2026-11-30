"""Central configuration for the replication package.

MODE "paper" (default) reproduces the manuscript sample.
MODE "demo" (set SOLAR_MODE=demo) switches to a small SYNTHETIC sample that exists only to
smoke-test the code. Nothing produced in demo mode is evidence about India's electricity market.
"""
import os
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODE = os.environ.get("SOLAR_MODE", "paper")
SEED = 20261111  # wild-cluster-bootstrap seed used in the paper

if MODE == "paper":
    DATA = ROOT / "data"
    OUT = ROOT / "results"
    SAMPLE_START = pd.Timestamp("2022-04-01")   # first day of IEX 15-minute data
    SAMPLE_END = pd.Timestamp("2025-05-31")     # June 2025 excluded (6 incomplete days)
    SCADA_END = pd.Timestamp("2023-12-31")      # SCADA workbooks cover the sample up to here
    HOURLY_START = pd.Timestamp("2024-01-01")   # hourly workbook covers the sample from here
    N_BOOT = 9999
elif MODE == "demo":
    DATA = ROOT / "tests" / "synthetic_data"
    OUT = ROOT / "tests" / "demo_output"
    SAMPLE_START = pd.Timestamp("2022-04-01")
    SAMPLE_END = pd.Timestamp("2022-12-31")
    SCADA_END = pd.Timestamp("2022-09-30")
    HOURLY_START = pd.Timestamp("2022-10-01")
    N_BOOT = 999
else:
    raise ValueError(f"Unknown SOLAR_MODE={MODE!r} (use 'paper' or 'demo')")

RAW = DATA / "raw"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"

SCADA_LABEL = f"{SAMPLE_START:%Y-%m}..{SCADA_END:%Y-%m}"
HOURLY_LABEL = f"{HOURLY_START:%Y-%m}..{SAMPLE_END:%Y-%m}"
