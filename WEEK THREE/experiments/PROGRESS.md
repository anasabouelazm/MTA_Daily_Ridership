# Week 3.1 Experiments — Completion Note

Status: **complete**. The notebook was executed top to bottom in a fresh
`python3` kernel (20 cells, 12 code cells, 0 errors, 0 unexecuted cells), and
all report CSVs and visualizations were regenerated. The official Week 3
models, forecasts and results were not modified. (A one-line row-count formula
in the Week 3 report was corrected separately; no metric changed.)

## Final results

| Experiment | Output | Decision |
| --- | --- | --- |
| A — additional models | 280 per-origin rows, 56 aggregate rows | Improvement confirmed for 3/14 pairs (LIRR h=7, Subways h=30); not adopted |
| B — extended HistGBM | 70 per-origin rows, 14 aggregate rows | Improvement over original HistGBM in 11/14 pairs; 4/14 meet the full rule (all h=30); not adopted |
| C — interval calibration | 588 nested + 42 descriptive final rows | No meaningful improvement; retain official intervals |
| D — robustness | 70 origin-level rows | Inconclusive for model change; all origins are in 2024 (limitation documented) |

Full details: [`README.md`](README.md) and
[`reports/Experiment_Results_Report.md`](reports/Experiment_Results_Report.md).

## Reproduce

```bash
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=2400 "WEEK THREE/experiments/python/MTA_Forecasting_Experiments.ipynb"
```

Experiment A is loaded from cache; set `MTA_RECOMPUTE_STATS=1` only to refit the
StatsForecast models (≈25.5 minutes).

## Preservation

No Week 1, Week 2 or original Week 3 file was modified by this experiment
layer. No commit or push was performed from this folder.
