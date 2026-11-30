# Week 3.1 — Experiment Results Report

**Scope.** Four experiments on top of the frozen Week 3 forecasting pipeline:
(A) additional statistical models, (B) a richer leakage-safe HistGBM feature
set, (C) prediction-interval calibration, and (D) origin-level robustness.

**Status.** All four experiments completed. The official Week 3 models,
forecasts and results were not modified. No candidate was adopted
automatically. No observation was removed, imputed or reweighted. A one-line
row-count formula in the Week 3 report was corrected during the audit; no
metric or forecast changed.

---

## 1. Executive summary

| Experiment | Decision | Evidence |
| --- | --- | --- |
| A — additional models | **Improvement confirmed for 3 of 14 system/horizon pairs** (not adopted) | LIRR h=7 AutoCES +6.2%, Subways h=30 AutoTBATS +10.9%, Subways h=30 AutoTheta +7.9%; each beat SeasonalNaive and won ≥2/3 of origins |
| B — feature engineering | **Improvement confirmed for 11 of 14 pairs over the original HistGBM**, but only **4 of 14** meet the full replacement rule (all h=30) | Four h=30 pairs pass every condition; every h=7 pair either fails the 5% bar or the origin-consistency bar against ETS/SeasonalNaive |
| C — interval calibration | **No meaningful improvement** | Best nested method varies by horizon; final 80% coverage moved from 63.4% (Week 3) to 58.5% (new methods), with 3 pairs better, 5 worse, 6 unchanged |
| D — robustness | **Inconclusive for model change** (audit only) | Reference models beat SeasonalNaive in 2/3 of h=7 origins and 70% of h=30 origins; worst MASE clusters in spring/summer 2024 |

The honest reading is that Week 3's selected models are hard to beat. There are
credible h=30 candidates, but evidence at h=7 is weak, and interval coverage
remains below nominal regardless of the calibration method.

---

## 2. Experimental design and guardrails

- **Data.** `WEEK ONE/MTA_Daily_Ridership_Cleaned.csv` only, 1,706 daily rows
  from 2020-03-01 to 2024-10-31, seven systems, units kept separate.
- **Horizons and origins.** The official Week 3 design: 6 weekly origins for
  h=7 and 4 monthly origins for h=30, all inside the development window.
- **Final test.** The last 60 days are held out. They are not used for model or
  calibration selection. Experiment C evaluates them only after the method is
  fixed on nested backtests, and reports the result as descriptive.
- **Metrics.** MAE, RMSE, WAPE, sMAPE and MASE, with mean validation MASE as the
  primary comparison metric.
- **Replacement rule.** A candidate is flagged only when it (1) improves mean
  validation MASE by ≥5%, (2) beats SeasonalNaive, and (3) is better than the
  reference model in ≥2/3 of the rolling origins.
- **No tuning on test data.** No random splits, no shuffling, no leakage from
  future target values into features.
- **Zeros and outliers.** Staten Island Railway's 32 zero weekends and all
  legitimate outliers are retained.

Reference reproduction succeeded: the 14 selected Week 3 rows were recomputed
from `backtesting_results.csv` with a maximum absolute MASE difference of
`5.55e-17`.

---

## 3. Experiment A — additional statistical models

### Method

Four StatsForecast models were backtested on the identical Week 3 origins:
AutoARIMA, AutoTheta, AutoTBATS and AutoCES, all with `season_length=7`. The
input series was trimmed to the development window before fitting
(`len(series) - 60`), and the resulting cutoff dates were asserted to equal the
Week 3 origins exactly. This produced 280 per-origin rows and 56 aggregate rows.

### Best candidate per system and horizon

| System | h | Best candidate | MASE | Reference MASE | SeasonalNaive MASE | Δ vs reference |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Access-A-Ride | 7 | AutoARIMA | 0.366 | 0.356 | 0.430 | −2.9% |
| Access-A-Ride | 30 | AutoARIMA | 0.732 | 0.712 | 0.785 | −2.7% |
| Bridges and Tunnels | 7 | AutoCES | 0.577 | 0.475 | 0.606 | −21.5% |
| Bridges and Tunnels | 30 | AutoCES | 0.675 | 0.667 | 0.814 | −1.2% |
| Buses | 7 | AutoCES | 0.312 | 0.312 | 0.377 | −0.1% |
| Buses | 30 | AutoCES | 0.602 | 0.610 | 0.610 | +1.4% |
| LIRR | 7 | AutoCES | 0.725 | 0.773 | 0.848 | **+6.2%** |
| LIRR | 30 | AutoCES | 1.139 | 1.172 | 1.304 | +2.8% |
| Metro-North | 7 | AutoTheta | 0.761 | 0.779 | 0.864 | +2.3% |
| Metro-North | 30 | AutoARIMA | 1.030 | 1.083 | 1.316 | +4.8% |
| Staten Island Railway | 7 | AutoCES | 0.330 | 0.347 | 0.431 | +4.7% |
| Staten Island Railway | 30 | AutoTheta | 0.746 | 0.730 | 0.730 | −2.2% |
| Subways | 7 | AutoARIMA | 0.364 | 0.339 | 0.339 | −7.5% |
| Subways | 30 | AutoTBATS | 0.671 | 0.753 | 0.869 | **+10.9%** |

### Candidates meeting the full replacement rule

| System | h | Candidate | Reference | Candidate MASE | Reference MASE | Δ vs reference | Origin wins |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| LIRR | 7 | AutoCES | ETS | 0.725 | 0.773 | +6.2% | 4/6 |
| Subways | 30 | AutoTBATS | ETS | 0.671 | 0.753 | +10.9% | 3/4 |
| Subways | 30 | AutoTheta | ETS | 0.694 | 0.753 | +7.9% | 3/4 |

### Decision

**Improvement confirmed for 3 of 14 pairs — not adopted.** LIRR h=7 AutoCES and
Subways h=30 (AutoTBATS or AutoTheta) are credible challengers. LIRR h=30
AutoCES (+2.8%) and Metro-North h=30 AutoARIMA (+4.8%) beat SeasonalNaive and the
reference on average but fall below the 5% bar. The rest lose.

Cost: 913.8 s for h=7 plus 615.2 s for h=30, about 25.5 minutes total.

---

## 4. Experiment B — extended HistGBM features

### Method

The original Week 3 HistGBM used lags 1/7/14/28, rolling mean/std over 7/14/28
days, and calendar features. The extended version adds:

- lags 21 and 28 (`lag_28` was already present; 21 is new),
- rolling standard deviations for 7 and 28 days,
- day-of-month, day-of-year and ISO week-of-year,
- an explicit weekend flag,
- a US federal holiday flag (known at forecast time).

Every target-derived feature is shifted before rolling, so the current day's
activity never enters its own predictors. Multi-step forecasts remain
recursive, and predictions are clipped at zero.

### Results

`Δ HistGBM` compares the extended model with the original Week 3 HistGBM.
`Δ reference` compares it with the model actually selected for that system and
horizon.

| System | h | Extended MASE | Original HistGBM | Δ HistGBM | Selected reference | Reference MASE | Δ reference | SeasonalNaive |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Access-A-Ride | 7 | 0.509 | 0.880 | +42.2% | ETS | 0.356 | −43.0% | 0.430 |
| Access-A-Ride | 30 | 0.913 | 1.528 | +40.2% | ETS | 0.712 | −28.1% | 0.785 |
| Bridges and Tunnels | 7 | 0.556 | 0.475 | −17.0% | HistGBM | 0.475 | −17.0% | 0.606 |
| Bridges and Tunnels | 30 | 0.626 | 0.667 | +6.1% | HistGBM | 0.667 | +6.1% | 0.814 |
| Buses | 7 | 0.433 | 0.361 | −19.9% | ETS | 0.312 | −38.9% | 0.377 |
| Buses | 30 | 0.544 | 0.639 | +14.9% | SeasonalNaive | 0.610 | +10.9% | 0.610 |
| LIRR | 7 | 0.691 | 1.022 | +32.4% | ETS | 0.773 | +10.7% | 0.848 |
| LIRR | 30 | 1.042 | 1.469 | +29.1% | ETS | 1.172 | +11.2% | 1.304 |
| Metro-North | 7 | 0.815 | 1.135 | +28.3% | ETS | 0.779 | −4.6% | 0.864 |
| Metro-North | 30 | 1.117 | 1.511 | +26.1% | ETS | 1.083 | −3.1% | 1.316 |
| Staten Island Railway | 7 | 0.346 | 0.493 | +29.8% | ETS | 0.347 | +0.2% | 0.431 |
| Staten Island Railway | 30 | 0.548 | 1.169 | +53.2% | SeasonalNaive | 0.730 | +25.0% | 0.730 |
| Subways | 7 | 0.335 | 0.459 | +27.0% | SeasonalNaive | 0.339 | +1.0% | 0.339 |
| Subways | 30 | 0.825 | 1.081 | +23.6% | ETS | 0.753 | −9.6% | 0.869 |

### Feature attribution

The extended features beat the original HistGBM by ≥5% in 11 of 14 pairs, with
consistent per-origin wins:

| System | h | Δ vs original HistGBM | Origin wins | Confirmed |
| --- | ---: | ---: | ---: | --- |
| Access-A-Ride | 7 | +42.2% | 6/6 | Yes |
| Access-A-Ride | 30 | +40.2% | 4/4 | Yes |
| Bridges and Tunnels | 7 | −17.0% | 1/6 | No |
| Bridges and Tunnels | 30 | +6.1% | 3/4 | Yes |
| Buses | 7 | −19.9% | 3/6 | No |
| Buses | 30 | +14.9% | 2/4 | No (50% < 2/3) |
| LIRR | 7 | +32.4% | 5/6 | Yes |
| LIRR | 30 | +29.1% | 4/4 | Yes |
| Metro-North | 7 | +28.3% | 5/6 | Yes |
| Metro-North | 30 | +26.1% | 4/4 | Yes |
| Staten Island Railway | 7 | +29.8% | 5/6 | Yes |
| Staten Island Railway | 30 | +53.2% | 4/4 | Yes |
| Subways | 7 | +27.0% | 4/6 | Yes |
| Subways | 30 | +23.6% | 4/4 | Yes |

### Candidates meeting the full replacement rule

| System | h | Reference | Extended MASE | Reference MASE | Δ | Origin wins |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Bridges and Tunnels | 30 | HistGBM | 0.626 | 0.667 | +6.1% | 3/4 |
| Buses | 30 | SeasonalNaive | 0.544 | 0.610 | +10.9% | 3/4 |
| LIRR | 30 | ETS | 1.042 | 1.172 | +11.2% | 3/4 |
| Staten Island Railway | 30 | SeasonalNaive | 0.548 | 0.730 | +25.0% | 3/4 |

### Decision

**Improvement confirmed for 11 of 14 pairs over the original HistGBM;
4 of 14 meet the full replacement rule (all h=30) — not adopted.** The extended
features are genuinely useful for the HistGBM model, but they do not make it
the best model at h=7, where ETS or SeasonalNaive remains stronger for most
systems. Bridges and Tunnels h=7 is worse than the original HistGBM, so the
feature set is not uniformly beneficial.

Cost: 38.6 s.

---

## 5. Experiment C — prediction-interval calibration

### Method

Four additive residual-shift methods were compared: `pooled`,
`horizon_step`, `rolling_recent`, and `conformal_scaled`, at 80%, 90% and 95%
levels. Selection used **nested rolling-origin backtests only**: for each origin,
calibration residuals come strictly from earlier origins. The winner per
(system, horizon, level) minimizes the absolute coverage gap, with Winkler score
as the tie-breaker. The final test set was then evaluated descriptively with the
method fixed.

### Nested backtest — best method per horizon and level

| Horizon | Level | Best method | Coverage | Gap | Winkler |
| ---: | ---: | --- | ---: | ---: | ---: |
| 7 | 80% | conformal_scaled | 69.4% | 10.6 pp | 113,336 |
| 7 | 90% | pooled | 80.6% | 9.4 pp | 146,024 |
| 7 | 95% | pooled | 86.2% | 8.8 pp | 202,079 |
| 30 | 80% | rolling_recent | 78.4% | 1.6 pp | 214,353 |
| 30 | 90% | horizon_step / pooled | 87.0% | 3.0 pp | 328,770 |
| 30 | 95% | rolling_recent | 95.1% | 0.1 pp | 401,610 |

At h=30 the nested coverage is close to nominal, especially at 95%. At h=7 no
method gets within 8.8 percentage points of nominal coverage.

### Final test — descriptive coverage after methods are fixed

| Horizon | Level | Mean coverage | Mean Winkler |
| ---: | ---: | ---: | ---: |
| 7 | 80% | 55.1% | 193,021 |
| 7 | 90% | 65.3% | 256,583 |
| 7 | 95% | 69.4% | 399,279 |
| 30 | 80% | 61.9% | 229,536 |
| 30 | 90% | 73.8% | 314,777 |
| 30 | 95% | 79.0% | 440,043 |

### Comparison with the official Week 3 80% intervals

| System | h | Chosen method | Week 3 coverage | New coverage | Δ |
| --- | ---: | --- | ---: | ---: | ---: |
| Access-A-Ride | 7 | conformal_scaled | 57.1% | 57.1% | 0.0 |
| Access-A-Ride | 30 | conformal_scaled | 70.0% | 70.0% | 0.0 |
| Bridges and Tunnels | 7 | conformal_scaled | 57.1% | 42.9% | −14.3 |
| Bridges and Tunnels | 30 | rolling_recent | 73.3% | 53.3% | −20.0 |
| Buses | 7 | conformal_scaled | 57.1% | 42.9% | −14.3 |
| Buses | 30 | conformal_scaled | 53.3% | 53.3% | 0.0 |
| LIRR | 7 | pooled | 100.0% | 100.0% | 0.0 |
| LIRR | 30 | horizon_step | 93.3% | 93.3% | 0.0 |
| Metro-North | 7 | pooled | 57.1% | 57.1% | 0.0 |
| Metro-North | 30 | rolling_recent | 63.3% | 50.0% | −13.3 |
| Staten Island Railway | 7 | pooled | 42.9% | 42.9% | 0.0 |
| Staten Island Railway | 30 | conformal_scaled | 70.0% | 70.0% | 0.0 |
| Subways | 7 | rolling_recent | 42.9% | 42.9% | 0.0 |
| Subways | 30 | rolling_recent | 50.0% | 43.3% | −6.7 |

Mean 80% coverage: **63.4% → 58.5%**. Three pairs improved (all by less than
0.01 pp, effectively ties), five got worse, six were unchanged. No method
reaches nominal coverage on the final test.

### Decision

**No meaningful improvement — retain the official Week 3 intervals.** The
nested selection does not transfer to the held-out period, and the h=7
undercoverage persists. This is a residual-distribution problem, not a missing
calibration switch. Adopting a method on these results would make reported
coverage worse.

Cost: 2.3 s (588 nested rows, 42 descriptive final rows).

---

## 6. Experiment D — robustness analysis

### Method

For each selected model, per-origin MASE is compared with the SeasonalNaive
MASE at the same origin. The analysis records period and season, dispersion,
worst origin, and whether the reference beats SeasonalNaive. No observation is
removed and no model is refitted.

### Results

| System | h | Model | Origins | Origin range | Mean MASE | Std | Worst MASE | Worst origin | Season | Beats SNaive |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | --- | --- | ---: |
| Access-A-Ride | 7 | ETS | 6 | 2024-07-21 → 2024-08-25 | 0.356 | 0.184 | 0.638 | 2024-08-11 | summer | 50% |
| Access-A-Ride | 30 | ETS | 4 | 2024-05-04 → 2024-08-02 | 0.712 | 0.261 | 0.893 | 2024-05-04 | spring | 50% |
| Bridges and Tunnels | 7 | HistGBM | 6 | 2024-07-21 → 2024-08-25 | 0.475 | 0.195 | 0.809 | 2024-08-04 | summer | 83% |
| Bridges and Tunnels | 30 | HistGBM | 4 | 2024-05-04 → 2024-08-02 | 0.667 | 0.139 | 0.806 | 2024-05-04 | spring | 75% |
| Buses | 7 | ETS | 6 | 2024-07-21 → 2024-08-25 | 0.312 | 0.126 | 0.508 | 2024-08-04 | summer | 67% |
| Buses | 30 | SeasonalNaive | 4 | 2024-05-04 → 2024-08-02 | 0.610 | 0.163 | 0.834 | 2024-05-04 | spring | — |
| LIRR | 7 | ETS | 6 | 2024-07-21 → 2024-08-25 | 0.773 | 0.197 | 1.053 | 2024-07-28 | summer | 50% |
| LIRR | 30 | ETS | 4 | 2024-05-04 → 2024-08-02 | 1.172 | 0.301 | 1.581 | 2024-05-04 | spring | 75% |
| Metro-North | 7 | ETS | 6 | 2024-07-21 → 2024-08-25 | 0.779 | 0.259 | 1.255 | 2024-07-28 | summer | 83% |
| Metro-North | 30 | ETS | 4 | 2024-05-04 → 2024-08-02 | 1.083 | 0.217 | 1.217 | 2024-07-03 | summer | 75% |
| Staten Island Railway | 7 | ETS | 6 | 2024-07-21 → 2024-08-25 | 0.347 | 0.160 | 0.588 | 2024-08-04 | summer | 67% |
| Staten Island Railway | 30 | SeasonalNaive | 4 | 2024-05-04 → 2024-08-02 | 0.730 | 0.195 | 0.887 | 2024-05-04 | spring | — |
| Subways | 7 | SeasonalNaive | 6 | 2024-07-21 → 2024-08-25 | 0.339 | 0.127 | 0.490 | 2024-08-04 | summer | — |
| Subways | 30 | ETS | 4 | 2024-05-04 → 2024-08-02 | 0.753 | 0.300 | 1.060 | 2024-06-03 | summer | 75% |

"Beats SNaive" is omitted for the three SeasonalNaive references (Buses h=30,
Staten Island Railway h=30, Subways h=7), where the self-comparison is zero by
construction. Excluding those, the selected models beat SeasonalNaive in
**2/3 of h=7 origins (36 rows) and 70% of h=30 origins (20 rows)**.

### Interpretation

- Volatility is substantial: standard deviations range from 0.126 to 0.301, and
  worst-origin MASE reaches 1.581 for LIRR h=30.
- The hardest origins cluster in spring/summer 2024. LIRR and Metro-North h=30
  are the least stable.
- **Seasonal limitation.** Every Week 3 origin lies in 2024: h=7 origins span
  2024-07-21 to 2024-08-25 and h=30 origins span 2024-05-04 to 2024-08-02. The
  `period` dimension therefore contains only `recent`, and seasons only
  `spring`/`summer`. The original plan mentioned an early-period comparison,
  but creating pre-2023 origins would change the frozen Week 3 design. The
  limitation is documented rather than worked around with invented origins.
- No observation was removed; Staten Island Railway zeros and all outliers
  remain.

### Decision

**Inconclusive for model change — audit only.** Robustness is documented, and
the reference models still beat SeasonalNaive in most origins, but the evidence
is confined to spring/summer 2024. No replacement is proposed.

Cost: < 0.1 s.

---

## 7. Cross-experiment conclusions

1. **The official Week 3 models are not obviously wrong.** Only 3 of 14 pairs
   pass Experiment A's rule and 4 of 14 pass Experiment B's rule. Most
   alternatives lose to the selected ETS/HistGBM/SeasonalNaive models.
2. **The strongest challengers are at h=30.** Subways h=30 AutoTBATS (+10.9%),
   LIRR h=30 extended HistGBM (+11.2%) and Staten Island Railway h=30 extended
   HistGBM (+25.0%) are worth a follow-up study with more origins.
3. **Feature engineering works for the model, not always for the system.**
   Extended features improve on the original HistGBM in 11/14 pairs, but the
   HistGBM family still loses to ETS at h=7 for most systems.
4. **Interval calibration is not the bottleneck.** Even the best nested method
   undercovers at h=7, and the held-out 80% coverage fell. Improving intervals
   requires better residual modeling or a different interval construction, not
   another quantile-shift variant.
5. **Nothing is adopted.** The official forecasts and reports stay as they are.

---

## 8. Reproduction and validation

- Notebook executed top to bottom in a fresh `python3` kernel: 20 cells,
  12 code cells, 0 errors, 0 unexecuted cells.
- Outputs: 7 CSVs and 5 PNGs in this folder.
- Reference reproduction: 14 selected rows, maximum absolute MASE difference
  `5.55e-17`.
- No test-set leakage: StatsForecast input is trimmed before the final 60 days;
  backtests use Week 3 origins; calibration is nested; the final test is
  descriptive only.
- Zeros and outliers preserved.
- Reproduce with:

```bash
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=2400 "WEEK THREE/experiments/python/MTA_Forecasting_Experiments.ipynb"
```

Experiment A is reused from cache unless `MTA_RECOMPUTE_STATS=1` is set. Total
measured cost: ≈25.5 min (A) + ≈50 s (reference reproduction, B, C, D).

---

## 9. Limitations

- Small origin count (6 for h=7, 4 for h=30) limits the power of the
  "≥2/3 origins" rule. No formal significance test is claimed.
- All origins are in 2024, so the robustness analysis cannot speak to COVID-era
  or early-recovery behavior.
- Prediction intervals are additive residual shifts on top of point forecasts;
  they cannot fix a misspecified residual distribution.
- StatsForecast adds one dependency (`statsforecast==2.1.1`). It is justified
  only by Experiment A.
- The experiments use the same seven systems and units as Week 3; no
  cross-system pooling was attempted, because units differ.
