## Project Files

Access the complete project files, datasets, notebooks, reports, and supporting materials through the Google Drive folder:

[**Open MTA Daily Ridership Project Files (Google Drive)**](https://drive.google.com/drive/folders/1dY0wvYLWFIlB9KH5k2PD1eCQFO9Ne39a?usp=drive_link)

---

# MTA Daily Ridership — Three-Week Analytics Project

End-to-end analysis of the MTA Daily Ridership dataset: data engineering,
exploratory analysis, daily forecasting, and a forecasting-experiment layer.
The project is organized as three sequential weeks plus a Week 3.1 experiment
folder; each stage consumes the validated output of the previous one.

| Stage | Focus | Entry point |
| --- | --- | --- |
| **Week 1** | Cleaning, validation, star schema, PostgreSQL load | [`WEEK ONE/README.md`](<WEEK ONE/README.md>) |
| **Week 2** | EDA, 12 analytical questions, SQL, visualizations | [`WEEK TWO/README.md`](<WEEK TWO/README.md>) |
| **Week 3** | Daily forecasting for 7 systems (7- and 30-day horizons) | [`WEEK THREE/README.md`](<WEEK THREE/README.md>) |
| **Week 3.1** | Additional models, feature engineering, interval calibration, robustness | [`WEEK THREE/experiments/README.md`](<WEEK THREE/experiments/README.md>) |

Reports:

- Week 2: [`Week_2_Analysis_Report.md`](<WEEK TWO/reports/Week_2_Analysis_Report.md>)
- Week 3: [`Week_3_Forecasting_Report.md`](<WEEK THREE/reports/Week_3_Forecasting_Report.md>)
- Week 3.1: [`Experiment_Results_Report.md`](<WEEK THREE/experiments/reports/Experiment_Results_Report.md>)

## Project at a glance

- **Data:** 1,706 consecutive daily rows, 2020-03-01 to 2024-10-31, seven MTA
  systems. Units differ (estimated riders, scheduled trips, vehicles) and are
  never summed across systems.
- **Warehouse:** `dim_date` (1,706), `dim_transportation` (7),
  `fact_daily_metrics` (11,942 = 1,706 × 7), with keys, checks and foreign keys.
- **Forecasting:** seven models per system and horizon, chronological rolling
  origins, a held-out final 60 days, and MASE as the primary metric.
- **Experiments:** `statsforecast` challengers, an extended HistGBM feature set,
  alternative interval calibrations, and an origin-level robustness audit.

### Headline results

| Week | Result |
| --- | --- |
| Week 1 | Raw and cleaned CSVs are byte-identical; all 14 source measures reconstruct exactly from the fact table |
| Week 2 | Last-12-month recovery: Access-A-Ride 117.5%, Bridges and Tunnels 101.1%, LIRR 87.5%, Metro-North 78.0%, Subways 71.3%, Buses 59.9%, SIR 50.9% |
| Week 2 | Sustained recovery (7-day mean ≥100 for 14 days) reached only by Access-A-Ride (2023-05-07) and Bridges and Tunnels (2021-12-04) |
| Week 3 | Selected-model validation MASE 0.312–1.172; held-out test MASE mean 0.700 and WAPE mean 4.11% |
| Week 3 | 30-day forecasts cover 2024-11-01 to 2024-11-30; 80% interval coverage is below nominal (59.2% h=7, 67.6% h=30) |
| Week 3.1 | 3/14 additional-model pairs and 4/14 extended-feature pairs pass the pre-registered replacement rule; no official model was changed |

## Repository structure

```text
MTA Project/
├── README.md                     # this landing page
├── requirements.txt              # validated Python environment
├── .gitignore
├── WEEK ONE/
│   ├── README.md
│   ├── MTA_Daily_Ridership_Cleaned.csv
│   ├── data/raw/MTA_Daily_Ridership.csv
│   ├── database/                 # dim_date, dim_transportation, fact_daily_metrics
│   ├── python/MTA_Processing.ipynb
│   └── sql/                      # schema + load
├── WEEK TWO/
│   ├── README.md
│   ├── python/                   # EDA notebook + analysis_utils.py
│   ├── sql/                      # four analytical query files
│   ├── visualizations/           # 12 PNGs
│   └── reports/                  # report + metric exports
└── WEEK THREE/
    ├── README.md
    ├── python/                   # forecasting notebook, utils, tests
    ├── models/model_metadata.json
    ├── reports/                  # five CSVs + forecasting report
    ├── forecasts/                # seven 30-day forecast CSVs
    ├── visualizations/           # 17 diagnostic/comparison PNGs
    └── experiments/
        ├── README.md
        ├── PROGRESS.md
        ├── python/               # experiment notebook + utils
        ├── reports/              # seven CSVs + experiment report
        └── visualizations/       # five PNGs
```

## Data flow

```text
MTA source CSV (immutable)
        │
        ▼
Week 1: validate → cleaned wide CSV → star-schema CSVs → PostgreSQL
        │
        ▼
Week 2: EDA, unit-free KPIs, SQL analysis, visualizations
        │
        ▼
Week 3: per-system daily forecasts, backtests, intervals, Nov 2024 forecasts
        │
        ▼
Week 3.1: challenger models, feature sets, calibration, robustness (no official change)
```

## Quick start

Python 3.13.5 was used for the validated runs. Install the pinned environment
from the repository root:

```bash
python -m pip install -r requirements.txt
```

PostgreSQL 18 and `psql` are required only for the SQL parts.

### 1. Week 1 — build the data layer

```bash
jupyter nbconvert --to notebook --execute --inplace "WEEK ONE/python/MTA_Processing.ipynb"

createdb mta_ridership
psql -d mta_ridership -v ON_ERROR_STOP=1 -f "WEEK ONE/sql/tables and relationships.sql"
psql -d mta_ridership -v ON_ERROR_STOP=1 -f "WEEK ONE/sql/load.sql"
```

### 2. Week 2 — analysis and SQL

```bash
jupyter nbconvert --to notebook --execute --inplace "WEEK TWO/python/MTA_Exploratory_Data_Analysis.ipynb"

psql -d mta_ridership -v ON_ERROR_STOP=1 -f "WEEK TWO/sql/daily_monthly_analysis.sql"
psql -d mta_ridership -v ON_ERROR_STOP=1 -f "WEEK TWO/sql/transportation_comparison.sql"
psql -d mta_ridership -v ON_ERROR_STOP=1 -f "WEEK TWO/sql/covid_impact_recovery.sql"
psql -d mta_ridership -v ON_ERROR_STOP=1 -f "WEEK TWO/sql/analytical_queries.sql"
```

### 3. Week 3 — forecasting

```bash
python -m pytest "WEEK THREE/python/test_forecasting_utils.py" -q
jupyter nbconvert --to notebook --execute --inplace "WEEK THREE/python/MTA_Time_Series_Forecasting.ipynb"
```

### 4. Week 3.1 — experiments (optional)

```bash
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=2400 "WEEK THREE/experiments/python/MTA_Forecasting_Experiments.ipynb"
```

Experiment A is loaded from cache. Set `MTA_RECOMPUTE_STATS=1` to refit the four
StatsForecast models (about 25.5 minutes).

All commands assume the repository root (the folder containing `WEEK ONE`,
`WEEK TWO` and `WEEK THREE`). On Windows, use the full path to `psql.exe` if it
is not on `PATH`, and run the commands in PowerShell or Git Bash.

## Analytical conventions

These rules are applied consistently across the three weeks:

- **Units stay separate.** Riders, scheduled trips and vehicles are never added
  together. Cross-system comparisons use the published recovery percentage,
  within-system indices, ratios or correlations.
- **Recovery is a comparison metric, not a forecasting target.** It is the
  source's `% of Comparable Pre-Pandemic Day`, affected by the February 2023
  methodology refresh and the 2023-11-10 one-day anomaly.
- **Zeros and outliers are real.** The 32 Staten Island Railway zero-activity
  weekends are retained; no observation is imputed, winsorized or deleted.
- **Time is respected.** All model validation uses chronological rolling
  origins. The final 60 days are held out for Week 3 and are never used for
  model or interval selection. There are no random splits.
- **No leakage.** Lag and rolling features use past values only; multi-step
  HistGBM forecasts are recursive; forecast values are clipped at zero.

## Data caveats

- LIRR and Metro-North values are modeled estimates; Bridges and Tunnels traffic
  is preliminary; Access-A-Ride reports scheduled trips, not completed trips.
- The source documentation says LIRR/Metro-North start on 2020-04-01, while the
  CSV contains March 2020 values. The CSV is retained as published.
- The documentation's wording about subways including Staten Island Railway
  conflicts with the CSV, which has a separate SIR column.
- Percentages are whole numbers, so very small activity can round to 0.
- Week 3.1 robustness covers only 2024 origins; COVID-era and early-recovery
  behavior is not represented in that audit.

## Validation status

- **Week 1:** raw/cleaned files byte-identical (SHA-256
  `6e3ff89e6cb35a0fda4c668b86f4388c2b111d446b42d7f745c00ef60c644dbf`);
  1,706 × 15 with no duplicates, missing values, negatives or date gaps;
  dimensions 1,706 / 7, and 11,942 facts with no duplicate grains or foreign-key
  violations. PostgreSQL constraint rejection tests were executed and rolled
  back.
- **Week 2:** headline metrics verified against `system_metrics.csv`;
  notebook executed from a fresh kernel; all four SQL files are read-only.
- **Week 3:** 10 utility tests; executed notebook (no cell errors); seven
  forecast files checked for 30 ordered, non-negative rows with valid intervals;
  held-out metrics reproduced from the saved CSVs.
- **Week 3.1:** notebook executed (20 cells, 12 code, 0 errors, 0 unexecuted);
  reference metrics reproduced to `5.55e-17`; seven experiment CSVs and five
  PNGs regenerated. All analytical outputs in Weeks 1–3 are unchanged; the audit
  only corrected documentation and a SQL window guard.

## Deliverables

- Validated cleaned dataset, star-schema exports and SQL load pipeline.
- Week 2 analytical report with 12 answered questions, 12 charts and metric
  exports.
- Week 3 forecasting report, seven 30-day forecast CSVs, model metadata and 17
  visualizations.
- Week 3.1 experiment report, seven comparison CSVs and five visualizations.
- This README plus per-week READMEs describing scope, execution and caveats.

## Power BI Dashboard

- Added the MTA Daily Ridership Power BI dashboard (`MTA Dashboard.pbix`) to provide an interactive view of the project's key metrics and analysis.

## Documentation & Presentation

- **Project Documentation:** [`docs/MTA_Project_Documentation.pdf`](docs/MTA_Project_Documentation.pdf) (Project Planning, Stakeholder Analysis, Database Design, and UI/UX Design)
- **Capstone Presentation:** [`presentation/MTA_Daily_Ridership_DEPI_Presentation.pdf`](presentation/MTA_Daily_Ridership_DEPI_Presentation.pdf) · [`presentation/README.md`](presentation/README.md)

## Team

| Member | Focus Area |
| --- | --- |
| Anas Ahmed Mohamed | Repository Management & Project Coordination |
| Ahmed Osama Ahmed | Data Engineering, EDA, Time Series Forecasting & Experiments |
| Ahmed Mohamed Mostafa | Power BI Dashboard Design & Development |
| Amr Khaled Mohamed | Data Analysis & Project Support |
| Mazen Mohamed Ahmed | Forecasting Evaluation & BI QA, Business Insights, Documentation & Presentation |
