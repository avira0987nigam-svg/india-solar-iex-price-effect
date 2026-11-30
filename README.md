# Solar generation and day-ahead electricity prices in India: replication package

Code to rebuild the analysis in *Solar generation and day-ahead electricity prices in India* (manuscript in preparation) from public data: the hourly panel, the primary estimate, the pre-specified checks S1 to S10, and a table comparing your run with the numbers reported in the paper.

**Question.** How much does an extra gigawatt of solar output lower the same-hour price on the Indian Energy Exchange (IEX) day-ahead market?
**Design.** One row per day and hour (27,504 hours on 1,146 days, April 2022 to May 2025). Log hourly price on same-hour solar, with a fixed effect for every day, a fixed effect for every hour of day within every year-month, and controls for same-hour demand and wind. Standard errors are clustered by calendar week, with a restricted wild cluster bootstrap as a check.
**Reported result.** About −0.0095 log points per GW (SE 0.0028), roughly −9% of price per +10 GW. The size moves across the specifications (−0.0054 to −0.0135), so read it with `docs/analysis_plan.md` and the paper's limitations section.

## What is, and is not, in this repository

| In the repository | Not in the repository (and why) |
|---|---|
| All code, from raw workbooks to estimates | IEX price files and the hourly panel built from them: IEX states "All rights reserved. Only correct quotation with attribution is permitted." |
| Paper's reported numbers (`reference/paper_targets.csv`) | Solar, wind and demand workbooks: large, and they have a public DOI (CC BY 4.0), so you download them yourself |
| Download instructions and a file-hash manifest | `POSOCO_data.csv`: the compiler states no licence |
| The estimation script exactly as run for the paper (`archive/`) | |
| A synthetic-data test with a known answer | |

You need to download the raw files yourself (`data/README.md`). The manifest lets you confirm you got the same files as the paper.

## Quick start

```bash
pip install -r requirements.txt            # Python 3.13 was used for testing

python tests/run_smoke_test.py             # 1. check the code works (synthetic data, a few minutes)

# 2. download the raw data into data/raw/ (see data/README.md), then:
python src/00_manifest.py write            #    record file hashes (first time)
python run_all.py                          #    steps 1-6
```

Open `results/reproduction_report.md`. Each quantity from the paper is marked **EXACT** (within rounding), **CLOSE** (within a looser tolerance, expected for the bootstrap p-values), or **MISMATCH**. `docs/replication_worksheet.md` says what to check if anything does not match.

## Pipeline

| Step | Script | Reads | Writes |
|---|---|---|---|
| 0 | `src/00_manifest.py` | `data/raw/**` | `data/MANIFEST.sha256` |
| 1 | `src/01_scada_to_blocks.py` | SCADA workbooks | `data/interim/scada_blocks/*.csv` (slow, resumable) |
| 2 | `src/02_build_intermediate.py` | step 1 output, hourly workbook | `data/interim/scada_15min_all.csv`, `hourly_2024_2025.csv` |
| 3 | `src/03_build_panel.py` | IEX files, step 2 output, POSOCO file | `data/processed/panel_hourly.csv` |
| 4 | `src/04_power.py` | panel | `results/power.csv` |
| 5 | `src/05_estimate.py` | panel, IEX, POSOCO | `results/results.csv`, `results_by_hour.csv`, `session_info.txt` |
| 6 | `src/06_compare_to_paper.py` | results, `reference/paper_targets.csv` | `results/reproduction_report.md` |

Seeds, sample dates and bootstrap draws (9,999) are in `src/config.py`.

## Layout

```
src/            pipeline code (steps 0-6, shared helpers, config)
reference/      the paper's reported numbers, used by step 6
data/           README with sources; raw/ interim/ processed/ are git-ignored
results/        outputs of a real run (committed after you run it)
docs/           analysis plan, data dictionary, replication worksheet
tests/          synthetic-data smoke test and a test of the comparison step
archive/        the scripts as run on 11 Nov 2026, kept verbatim for provenance
```

## Provenance and honest limits

- `archive/original_scripts_2026-11-11/16_hourly_estimate.py` is the estimation script as it was run once for the paper. Its SHA-256 is `10c7933da9af87edbe35643ed0b4ebade16a10aaca69925f1f9a7208422acc84`, the value recorded in the manuscript. `src/05_estimate.py` keeps its estimator, bootstrap and specifications unchanged; only paths, dates and output files differ (listed at the top of that file).
- Steps 1 and 2 (turning the SCADA and hourly workbooks into the intermediate files) are re-implementations, because the session copies of those two scripts were not recoverable verbatim. If a real run does not reproduce, look there first.
- The synthetic test shows the code runs end to end and recovers a known effect. It is not evidence about India.
- The estimate relates realised solar output (after any curtailment) to day-ahead prices formed on forecasts, and in 17.7% of hours at least one block clears at the regulatory ceiling, so prices there are censored. The paper discusses both.

## AI assistance

Parts of the analysis and replication code were written with the assistance of Claude (Anthropic). The specification and its interpretation are the author's; see the disclosure statement in the paper.

## Citation and licence

Cite via `CITATION.cff`. Code is released under the MIT licence (`LICENSE`). The data sources keep their own terms, summarised in `data/README.md`.
