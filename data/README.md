# Data: sources, access, terms

Three public sources feed the analysis. Download them into `data/raw/` as shown, run `python src/00_manifest.py write`, and keep the manifest with your results.

| Folder | What | Source | Terms | Downloaded for the paper |
|---|---|---|---|---|
| `data/raw/iex/` | IEX day-ahead market clearing price (MCP, Rs/MWh) in 15-minute blocks, April 2022 to May 2025 | IEX market snapshot page: https://www.iexindia.com/market-data/day-ahead-market/market-snapshot | IEX: "All rights reserved. Only correct quotation with attribution is permitted." **Do not redistribute the files or panels built from them.** | 10 and 11 Nov 2026 |
| `data/raw/scada/` | Monthly SCADA workbooks of all-India solar, wind and demand, Sep 2021 to Dec 2023 (5-minute readings to Sep 2022, 10-second readings from Oct 2022) | Mukherjee, Kalita and Kumar (2025), Mendeley Data, version 2, https://doi.org/10.17632/y58jknpgs8.2 | CC BY 4.0 | 10 Nov 2026 |
| `data/raw/hourly/` | One hourly workbook (sheet `Report`) of demand, wind and solar, Jan 2024 to Jun 2025 | Same Mendeley dataset | CC BY 4.0 | 10 Nov 2026 |
| `data/raw/posoco/` | `POSOCO_data.csv`: daily Grid-India (POSOCO) series, used for the 20% solar sanity rule and check S8 | Andrew, R., "Indian Energy and Emissions Data", https://robbieandrew.github.io/india/data/POSOCO_data.csv; compiled from Grid-India daily reports (https://grid-india.in/en/reports/daily-psp-report) | No licence stated on the page; do not redistribute | *add your download date* |

Suggested citation for the compiled daily file: Andrew, R. "Indian Energy and Emissions Data", https://robbieandrew.github.io/india/.

## Expected files

- **IEX**: monthly Excel exports (`.xlsx`), any file names. Each data row has: date (`dd-mm-yyyy`), hour, time block (`00:00 - 00:15`), purchase bid, sell bid, MCV, scheduled volume, MCP. The IEX page says 15-minute data exist from delivery day 1 April 2022. Duplicate days across files are fine; the loader keeps one copy of each block and warns if the copies disagree.
- **SCADA**: files named `<Month>_<Year>.xlsx` for September 2021 to December 2023 (sheet `Sheet1`, two header rows). The loader ignores a duplicate `March_2023_1.xlsx`, tolerates the misspelling `Novemeber`, and strips a leading 8-character download hash.
- **Hourly**: exactly one `.xlsx` in `data/raw/hourly/` (sheet `Report`, columns date-time `dd-mm-yyyy HH:MM:SS`, demand, wind, solar, total, in MW, hour-beginning, plus a final `Sum` row).
- **POSOCO**: `data/raw/posoco/POSOCO_data.csv` with a `yyyymmdd` column and `India: SolarGen` in million units per day.

## Things that can make a rerun differ from the paper

- The Andrew file is updated over time, so earlier days can be revised. Record the date you downloaded it and its hash.
- The Mendeley dataset has versions. The paper uses version 2.
- Check the manifest (`python src/00_manifest.py check`) before comparing results.

## Why the panel is not published

`data/processed/panel_hourly.csv` contains IEX prices, so it inherits IEX's terms. The manuscript's data availability statement says the derived panel will be deposited; confirm with IEX that this is permitted before doing so, or deposit only the non-price columns (`solar`, `wind`, `dem`, `src`) and let readers rebuild prices from their own IEX downloads.
