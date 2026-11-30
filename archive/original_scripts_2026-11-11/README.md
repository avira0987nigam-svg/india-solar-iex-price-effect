# Scripts as run on 11 November 2026

These are the scripts behind the paper's estimates, kept as they were written, for provenance. They are **records, not runnable code**: they point at the original session's folders (`/mnt/user-data/uploads`, `/home/claude/solar`). Use `src/` to rerun.

| File | Role | Verification |
|---|---|---|
| `16_hourly_estimate.py` | Primary estimate and checks S1 to S10, run once | SHA-256 `10c7933da9af87edbe35643ed0b4ebade16a10aaca69925f1f9a7208422acc84`, identical to the value recorded in the manuscript |
| `14_panel.py` | Builds the hourly panel with the pre-specified cleaning rules | Recovered from the same session log; not hash-verified |
| `hfe.py` | Fixed-effects absorption helper | Recovered from the same session log; not hash-verified |
| `15_power_pooled.py` | Pre-estimation power check (computes no solar coefficient) | Recovered from the same session log; not hash-verified |

Not archived: `11_scada_to_blocks.py` and the step that merged its output with the hourly workbook (`12_scada_audit.py`). Their copies in the session log were incomplete. `src/01_scada_to_blocks.py` and `src/02_build_intermediate.py` re-implement them, keeping the parsing logic that could be recovered.

How `src/` differs from these scripts: `src/05_estimate.py` and `src/03_build_panel.py` carry the same logic with paths, sample dates and output locations moved into `src/config.py`, a shared loader for the IEX and POSOCO files, a `key` column in the results table, and logging to `results/logs/`.
