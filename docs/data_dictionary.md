# Data dictionary

## `data/interim/scada_blocks/<Month>_<Year>.csv` (step 1)

15-minute means of the SCADA readings in one workbook. Index/column `blk` is the block start (IST).

| Column | Meaning | Unit |
|---|---|---|
| `solar` | All-India solar (`ALL_IND_SOLAR\|P`), as read | MW |
| `solar_clip` | `solar` with negative readings set to 0 | MW |
| `wind`, `demand`, `hydro`, `gas`, `nuclear`, `thermal` | All-India series (`ALL_INDIA_WIND\|P`, `NLDC_DEMAND\|P`, `TOTAL_NLDC_HYD\|P`, `TOTAL_NLDC_GAS\|P`, `TOTAL_NLDC_NPC\|P`, `TOTAL_THM_ONLY\|P`) | MW |
| `n_rows`, `n_solar`, `n_demand` | Raw readings in the block | count |
| `src` | Source workbook | text |

## `data/interim/scada_15min_all.csv` (step 2)

All blocks from all workbooks, one row per `blk`. If a block appears in two workbooks, the copy built from more raw readings is kept.

## `data/interim/hourly_2024_2025.csv` (step 2)

Hourly workbook after cleaning: `t` (hour-beginning timestamp), `ts` (original text), `demand`, `wind`, `solar`, `total` (MW).

## `data/processed/panel_hourly.csv` (step 3)

One row per day and hour. Contains IEX prices, so it is git-ignored.

| Column | Meaning | Unit |
|---|---|---|
| `dt` | Delivery date | date |
| `h` | Hour of day, 0 to 23, hour-beginning IST | integer |
| `solar`, `wind`, `dem` | All-India solar, wind, demand (solar negatives set to 0) | GW |
| `src` | `scada` (to Dec 2023) or `hourly` (from Jan 2024) | text |
| `mean` | Mean of the four IEX market clearing prices in the hour | Rs/MWh |
| `capblk` | True if any of the four blocks is at the month's price ceiling | bool |
| `lp` | `log(mean)`, the outcome | log Rs/MWh |
| `ym` | Year-month, e.g. `2022-04` | text |
| `wk` | Week index counted from the first sample day (cluster variable) | integer |

`05_estimate.py` adds `hym` (= `ym` + `_` + `h`, the hour-by-year-month group) in memory.

## `results/results.csv` (step 5)

One row per specification. `key` is `PRIMARY`, `S1`, `S2`, `S3`, `S4`, `S6_same`, `S6_lead`, `S7`, `S8`, `S9a`, `S9b`, `S10`. Columns: `N` (hours), `days`, `G` (week clusters), `b` (coefficient), `se`, `t`, `p_one_sided` (lower tail of t(G−1)), `ci_lo`, `ci_hi` (95%), `pct_per_10GW` (100·(exp(10b)−1); not for S4), and for the primary row `wcb_p_one`, `wcb_p_two` (bootstrap) and `se_day_cluster`.

## `results/results_by_hour.csv` (S5)

Coefficient `b`, `se` and `t` for each hour 0 to 23. Hours 0 to 5 and 19 to 23 have almost no solar and are not interpretable.

## `results/power.csv` (step 4)

`mde80`: the effect (per GW) detectable with 80% power at 5% two-sided, from the design's standard error.
