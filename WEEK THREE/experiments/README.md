# Week 3.1 — Forecasting Experiments

This folder contains the Week 3.1 experiments. They stress-test the official
Week 3 forecasting pipeline without changing it: additional statistical models,
a richer HistGBM feature set, alternative prediction-interval calibrations, and
an origin-level robustness audit.

**The official Week 3 models, forecasts and results are unchanged.** Every
experiment writes only under `WEEK THREE/experiments/`, and a candidate is never
adopted automatically. (A one-line row-count formula in the Week 3 report was
corrected during the audit; no metric or forecast changed.)

## Guardrails

- Only the development window is used for fitting and selection. The final
  60-day test set is never used to choose a model, tune a parameter, or pick an
  interval method.
- All splits are chronological. No random splits.
- The Week 3 origins, horizons (7 and 30 days) and metrics (MAE, RMSE, WAPE,
  sMAPE, MASE) are reused unchanged.
- Published zeros and legitimate outliers are retained. No observation is
  imputed or removed.
- A candidate is flagged only if it improves mean validation MASE by at least
  5%, beats SeasonalNaive, **and** is better than the reference in at least two
  thirds of rolling origins.

## Folder structure

```text
WEEK THREE/experiments/
├── README.md
├── PROGRESS.md
├── python/
│   ├── experiment_utils.py
│   └── MTA_Forecasting_Experiments.ipynb   # executed, 12 code cells
├── reports/
│   ├── additional_backtest_details.csv         # A, 280 per-origin rows
│   ├── additional_model_comparison.csv         # A, 56 aggregate rows
│   ├── feature_engineering_backtest_details.csv # B, 70 per-origin rows
│   ├── feature_engineering_comparison.csv      # B, 14 aggregate rows
│   ├── interval_calibration_comparison.csv     # C, 588 nested + 42 final
│   ├── robustness_analysis.csv                 # D, 70 rows
│   ├── experiment_decisions.csv                # combined A/B decision table
│   └── Experiment_Results_Report.md
└── visualizations/
    ├── 01_additional_models_mase.png
    ├── 02_feature_engineering_delta.png
    ├── 03_interval_calibration_coverage.png
    ├── 04_interval_width_winkler.png
    └── 05_robustness_origins.png
```

`PROGRESS.md` is kept as a short historical note; the report and this README are
the current description.

## How to run

Run from the repository root (the folder containing `WEEK ONE`, `WEEK TWO` and
`WEEK THREE`):

```bash
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=2400 "WEEK THREE/experiments/python/MTA_Forecasting_Experiments.ipynb"
```

Experiment A (the four StatsForecast models) is the expensive step: about
25.5 minutes in total on the validated machine (913.8 s for h=7, 615.2 s for
h=30). The notebook reuses the cached per-origin results when they exist. Set
`MTA_RECOMPUTE_STATS=1` only when you deliberately want to refit them.

The remaining experiments are fast: reference reproduction ≈ 7.5 s, Experiment
B ≈ 38.6 s, Experiment C ≈ 2.3 s, Experiment D < 0.1 s.

## Requirements

The experiments add exactly one runtime dependency to Week 3: `statsforecast`
(validated with 2.1.1). Everything else is already used by the official
pipeline. See `requirements.txt` at the repository root.

## Results at a glance

| Experiment | Question | Outcome | Official model changed? |
| --- | --- | --- | --- |
| A — additional models | Do AutoARIMA / AutoTheta / AutoTBATS / AutoCES beat the selected models? | **Improvement confirmed for 3 of 14 system/horizon pairs** (LIRR h=7, Subways h=30) | No |
| B — feature engineering | Does a richer leakage-safe HistGBM feature set help? | **Improvement confirmed for 11 of 14 pairs over the original HistGBM**, and 4 of 14 pairs meet the full replacement rule (all h=30) | No |
| C — interval calibration | Can alternative calibration methods reach nominal coverage? | **No meaningful improvement** — final 80% coverage fell from 63.4% to 58.5% | No |
| D — robustness | How stable are the selected models across origins and seasons? | **Inconclusive for model change** (audit only); reference models beat SeasonalNaive in 2/3 of h=7 and 70% of h=30 origins | No |

The full analysis, tables and limitations are in
[`reports/Experiment_Results_Report.md`](reports/Experiment_Results_Report.md).

## Key limitations

- All Week 3 backtest origins fall in 2024. Experiment D therefore covers only
  spring/summer 2024 ("recent"), not the COVID or early-recovery years. Earlier
  origins cannot be added without changing the official Week 3 design, so the
  limitation is reported instead of worked around.
- There are only 6 weekly and 4 monthly origins per system. Per-origin
  consistency is a useful guard but a small sample; 4 origins means a single
  origin is 25% of the evidence.
- Interval coverage remains below nominal even with the best nested method,
  especially at h=7. That points to residual-distribution misspecification, not
  to a missing calibration switch.
- Bridges and Tunnels uses HistGBM, whose extended-feature variant is worse at
  h=7. Feature engineering is not uniformly beneficial.

## Reproduction status

The notebook was executed top to bottom in a fresh `python3` kernel: 20 cells,
12 code cells, 0 errors, 0 unexecuted cells. All 7 report CSVs and 5 PNGs were
regenerated from the saved intermediate results. Reference metrics reproduce
the official Week 3 values to floating-point precision (maximum absolute MASE
difference `5.55e-17` across the 14 selected rows).
