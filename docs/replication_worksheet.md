# Replication worksheet

Fill this in each time you (or anyone else) reproduce the paper. Commit the completed copy under `docs/runs/` if you want a public record.

## 1. Run record

| Item | Value |
|---|---|
| Date of run | |
| Person | |
| Git commit of this repository | |
| Operating system | |
| Python, numpy, pandas, scipy, openpyxl | (copy from `results/session_info.txt`) |
| `data/MANIFEST.sha256` matches the paper's files? | yes / no / first run |
| Download date of `POSOCO_data.csv` | |
| Mendeley dataset version used | (paper: version 2) |

## 2. Steps

- [ ] `python tests/run_smoke_test.py` prints `SMOKE TEST PASSED` (synthetic data; checks the code, not India)
- [ ] IEX files in `data/raw/iex/`, covering 1 April 2022 to 31 May 2025
- [ ] SCADA workbooks in `data/raw/scada/` (Sep 2021 to Dec 2023)
- [ ] Hourly workbook in `data/raw/hourly/`
- [ ] `POSOCO_data.csv` in `data/raw/posoco/`
- [ ] `python src/00_manifest.py write`, then commit `data/MANIFEST.sha256`
- [ ] `python run_all.py` finishes without error
- [ ] `results/reproduction_report.md` has no MISMATCH rows
- [ ] Logs in `results/logs/` show the 7 days dropped by the 20% solar rule (1 Sep 2022, 24 and 25 Apr 2024, 16 Jun 2024, 6 to 8 Mar 2025) and 4 days dropped for fewer than 24 valid hours

## 3. Outcome

| Status | Count |
|---|---|
| EXACT | |
| CLOSE | |
| MISMATCH | |
| NOT RUN | |

## 4. If something does not match

Work from the data inwards. The first row that fails tells you where to look.

| First failing quantities | Likely cause | Where to look |
|---|---|---|
| `panel.*` counts (days, hours, days by source) | Missing or extra raw files; a different version of a download | `data/MANIFEST.sha256`; the day counts printed by `results/logs/03_build_panel.txt` |
| `panel.mean_price`, `capped_share` | IEX files incomplete or from a different vintage | `results/logs/03_build_panel.txt` (cap table by month) |
| `panel.solar_mean`, `solar_max` | SCADA or hourly parsing | Steps 1 and 2 (re-implemented, not byte-verified), `results/logs/02_build_intermediate.txt` |
| Counts match, `primary.b` differs by more than rounding | A different POSOCO file version changes which days the 20% rule drops | Dropped-day list in the step 3 log |
| Only `wcb_p_*` differ | Monte Carlo draws differ across numpy versions: acceptable if CLOSE | Compare `session_info.txt` |
| Everything off by a constant factor in solar | Unit or timestamp issue in a workbook | Step 2 log; the S10 row |

If a mismatch persists after these checks, do not edit the target table to match: report the discrepancy.

## 5. Notes

