# Analysis design, as implemented

This summarises the design as it is coded in `src/`. The original dated plan (written 11 November 2026, before any hourly solar coefficient was estimated) is a separate document: add it here unmodified as `docs/SPEC_v2.md` so the timestamp evidence stays intact.

## Model

For day *d* and hour *h* (hour-beginning, Indian Standard Time):

log(price<sub>dh</sub>) = b · solar<sub>dh</sub> + c<sub>1</sub> · demand<sub>dh</sub> + c<sub>2</sub> · wind<sub>dh</sub> + α<sub>d</sub> + γ<sub>h,ym</sub> + ε<sub>dh</sub>

- price: mean of the four IEX 15-minute market clearing prices in the hour (Rs/MWh)
- solar, demand, wind: all-India, GW (all-India SCADA to Dec 2023, hourly workbook from Jan 2024)
- α<sub>d</sub>: a fixed effect for every day
- γ<sub>h,ym</sub>: a fixed effect for every hour of day within every **year-month** (24 × 38 = 912 groups in the full sample)
- the fixed effects are absorbed by alternating projections (`src/hfe.py`)

## Inference

- Standard errors clustered by calendar week (166 clusters), t(G−1) critical values.
- Restricted wild cluster bootstrap by week, Rademacher weights, 9,999 draws, seed 20261111.
- Day-clustered SE reported for reference.

## Sample rules (fixed before estimation)

1. SCADA 15-minute blocks with demand below 70% of that day's median (including exact zeros) are set missing; an hour is kept if at least 2 of its 4 blocks are valid.
2. A day is dropped if its solar energy differs from the POSOCO daily total by more than 20%.
3. A day is kept only with 24 valid hours.
4. Sample: 1 April 2022 to 31 May 2025 (June 2025 excluded: 6 incomplete days).

## Price ceiling

For each month, the ceiling is the month's maximum price if that value occurs in at least 20 blocks, otherwise the month has no ceiling. An hour is "capped" if any of its blocks is at the ceiling. In the paper the ceiling was Rs 20,000/MWh in April 2022, Rs 12,000 from May 2022 and Rs 10,000 from April 2023.

## Checks

| ID | Check |
|---|---|
| S1 | Daytime hours 8 to 15 only |
| S2 | No demand control (wind kept) |
| S3 | 15-minute blocks, SCADA period only |
| S4 | Solar as a percentage of demand (per percentage point) |
| S5 | Separate coefficient for each hour of day |
| S6 | Placebo: add next-day same-hour solar |
| S7 | Drop hours with any block at the ceiling |
| S8 | Rescale solar so each day's total equals the POSOCO total |
| S9a, S9b | SCADA period only; hourly-workbook period only |
| S10 | Shift hourly-workbook timestamps by one hour |

The pre-estimation power check (`src/04_power.py`) computes the minimum detectable effect at 80% power from the design alone. The informativeness rule fixed in advance: a pooled minimum detectable effect above 0.012 per GW means the design is uninformative.

## Reading the results

The reported estimate is a reduced-form relation between realised solar output and the exchange price, in a market that clears about 3 to 4% of Indian electricity. It is not the slope of a structural supply curve and does not measure savings to consumers. Evening and night hours cannot be interpreted because solar is near zero and prices often sit at the ceiling.
