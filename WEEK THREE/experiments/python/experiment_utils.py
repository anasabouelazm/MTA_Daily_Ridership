"""Reusable utilities for Week 3.1 forecasting experiments.

This module never modifies the original Week 3 deliverables. All outputs are
written under WEEK THREE/experiments/. Only the development window is used for
model selection, feature comparison and interval calibration.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd


# Locate the repository through the original Week 3 module, preserving its
# validated environment-variable behaviour.
_WEEK3_PYTHON = Path(__file__).resolve().parents[2] / "python"
sys.path.insert(0, str(_WEEK3_PYTHON))
import forecasting_utils as fu  # noqa: E402

EXPERIMENT_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = EXPERIMENT_DIR / "reports"
VIZ_DIR = EXPERIMENT_DIR / "visualizations"
for _directory in (REPORT_DIR, VIZ_DIR):
    _directory.mkdir(parents=True, exist_ok=True)

SEED = fu.SEED
ORIGINAL_MODEL_COMPARISON = fu.REPORT_DIR / "model_comparison.csv"
ORIGINAL_BACKTEST = fu.REPORT_DIR / "backtesting_results.csv"
ORIGINAL_TEST_EVAL = fu.REPORT_DIR / "test_evaluation.csv"
ORIGINAL_COVERAGE = fu.REPORT_DIR / "interval_coverage.csv"

STATSFORECAST_MODELS = ["AutoARIMA", "AutoTheta", "AutoTBATS", "AutoCES"]
LEVELS = (0.80, 0.90, 0.95)


# ---------------------------------------------------------------------------
# Reference results
# ---------------------------------------------------------------------------
def load_reference() -> dict:
    """Load original selected models and backtest results as the reference."""
    comparison = pd.read_csv(ORIGINAL_MODEL_COMPARISON)
    selected = comparison[comparison["selected"]][
        ["transport", "horizon", "model", "MAE", "RMSE", "WAPE", "sMAPE", "MASE", "MASE_improvement_pct"]
    ].rename(columns={"model": "reference_model"})
    backtest = pd.read_csv(ORIGINAL_BACKTEST)
    test_eval = pd.read_csv(ORIGINAL_TEST_EVAL)
    coverage = pd.read_csv(ORIGINAL_COVERAGE)
    return {
        "comparison": comparison,
        "selected": selected.reset_index(drop=True),
        "backtest": backtest,
        "test": test_eval,
        "coverage": coverage,
    }


def seasonal_naive_baseline() -> pd.DataFrame:
    """Original Week 3 SeasonalNaive mean MASE per system and horizon.

    Candidate backtests contain only the candidate models, so their aggregate
    frames have no SeasonalNaive row. This helper supplies the baseline that the
    replacement rule needs.
    """
    comparison = load_reference()["comparison"]
    return (
        comparison[comparison["model"] == "SeasonalNaive"][["transport", "horizon", "MASE"]]
        .rename(columns={"MASE": "seasonal_naive_MASE"})
        .reset_index(drop=True)
    )


def reference_predictions_by_system(series: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Recompute reference-model backtest metrics and residuals on development data only."""
    reference = load_reference()["selected"]
    summaries, residuals = [], []
    for _, row in reference.iterrows():
        name, horizon, model_name = row["transport"], int(row["horizon"]), row["reference_model"]
        s = series[name]
        summary, residual = fu.backtest_series(
            s,
            horizon,
            models={model_name: fu.model_registry()[model_name]},
            origins=fu.make_origins(s, horizon),
        )
        summaries.append(summary)
        residuals.append(residual)
    return pd.concat(summaries, ignore_index=True), pd.concat(residuals, ignore_index=True)


# ---------------------------------------------------------------------------
# Experiment A — statsforecast candidate models
# ---------------------------------------------------------------------------
def statsforecast_backtest(series: dict[str, pd.Series], horizon: int) -> tuple[pd.DataFrame, float]:
    """Backtest AutoARIMA/AutoTheta/AutoTBATS/AutoCES on identical origins.

    The input frame is restricted to the development window, so the held-out
    final 60 days are never used for fitting or model selection.
    """
    from statsforecast import StatsForecast
    from statsforecast.models import AutoARIMA, AutoCES, AutoTBATS, AutoTheta

    frames = []
    for name, s in series.items():
        development = s.iloc[: len(s) - fu.TEST_SIZE]
        frames.append(
            pd.DataFrame({"unique_id": name, "ds": development.index, "y": development.values})
        )
    long = pd.concat(frames, ignore_index=True)

    models = [
        AutoARIMA(season_length=fu.SEASONAL_PERIOD, stepwise=True),
        AutoTheta(season_length=fu.SEASONAL_PERIOD),
        AutoTBATS(season_length=fu.SEASONAL_PERIOD),
        AutoCES(season_length=fu.SEASONAL_PERIOD),
    ]
    sf = StatsForecast(models=models, freq="D", n_jobs=1)

    start = time.time()
    cv = sf.cross_validation(
        df=long,
        h=horizon,
        n_windows=fu.BACKTEST_WINDOWS[horizon],
        step_size=fu.BACKTEST_STEP[horizon],
    )
    elapsed = time.time() - start

    column_map = {"AutoARIMA": "AutoARIMA", "AutoTheta": "AutoTheta", "AutoTBATS": "AutoTBATS", "CES": "AutoCES"}
    rows = []
    for (name, cutoff), group in cv.groupby(["unique_id", "cutoff"]):
        cutoff = pd.Timestamp(cutoff)
        group = group.sort_values("ds")
        actual = group["y"].to_numpy(dtype="float64")
        s = series[name]
        position = s.index.get_loc(cutoff)
        train = s.iloc[: position + 1]
        for source_column, model_name in column_map.items():
            prediction = np.asarray(group[source_column], dtype="float64")
            if not np.all(np.isfinite(prediction)):
                rows.append(
                    {"transport": name, "model": model_name, "horizon": horizon,
                     "origin": cutoff, "status": "FAILED: non-finite forecast"}
                )
                continue
            prediction = fu.safe_forecast(prediction)
            rows.append(
                {
                    "transport": name,
                    "model": model_name,
                    "horizon": horizon,
                    "origin": cutoff,
                    "status": "OK",
                    **fu.compute_metrics(actual, prediction, train.values),
                }
            )
    result = pd.DataFrame(rows)
    expected = fu.make_origins(series[fu.SYSTEM_NAMES[0]], horizon)
    actual_origins = sorted(pd.Timestamp(x) for x in cv["cutoff"].unique())
    assert actual_origins == expected, f"statsforecast origins differ from Week 3 for h={horizon}"
    return result, elapsed


# ---------------------------------------------------------------------------
# Experiment B — leakage-safe extended HistGBM features
# ---------------------------------------------------------------------------
def _extended_feature_frame(history: pd.Series) -> pd.DataFrame:
    """Lag 1/7/14/21/28, rolling statistics, calendar and holiday features.

    All target-derived values are shifted before rolling, so the current day's
    activity never enters its own features. Holiday dates come from pandas'
    built-in USFederalHolidayCalendar and are known at forecast issuance time.
    """
    from pandas.tseries.holiday import USFederalHolidayCalendar

    frame = pd.DataFrame({"y": np.asarray(history, dtype="float64")}, index=history.index)
    features = pd.DataFrame(index=frame.index)
    for lag in (1, 7, 14, 21, 28):
        features[f"lag_{lag}"] = frame["y"].shift(lag)
    past = frame["y"].shift(1)
    for window in (7, 14, 28):
        features[f"roll_mean_{window}"] = past.rolling(window, min_periods=window).mean()
    for window in (7, 28):
        features[f"roll_std_{window}"] = past.rolling(window, min_periods=window).std()

    index = pd.DatetimeIndex(history.index)
    features["dayofweek"] = index.dayofweek
    features["dayofmonth"] = index.day
    features["month"] = index.month
    features["dayofyear"] = index.dayofyear
    features["weekofyear"] = index.isocalendar().week.astype(int).to_numpy()
    features["is_weekend"] = (index.dayofweek >= 5).astype(int)
    holidays = USFederalHolidayCalendar().holidays(
        start=index.min() - pd.Timedelta(days=10), end=index.max() + pd.Timedelta(days=10)
    )
    features["is_holiday"] = index.isin(holidays).astype(int)
    return features


def forecast_histgbm_extended(train: pd.Series, horizon: int, future_dates=None) -> np.ndarray:
    """Recursive HistGBM using the extended leakage-safe feature set."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.pipeline import Pipeline

    if future_dates is None:
        raise ValueError("future_dates is required")
    feature_all = _extended_feature_frame(train)
    usable = feature_all.notna().all(axis=1)
    X_train, y_train = feature_all.loc[usable], train.loc[usable]
    if len(X_train) == 0:
        raise ValueError("no usable training rows")
    model = Pipeline(
        [("regressor", HistGradientBoostingRegressor(random_state=SEED, max_iter=200, learning_rate=0.05))]
    )
    model.fit(X_train, y_train)

    full_index = train.index.append(pd.DatetimeIndex(future_dates))
    history = pd.Series(np.nan, index=full_index, dtype="float64")
    history.loc[train.index] = np.asarray(train, dtype="float64")
    predictions = []
    for date in pd.DatetimeIndex(future_dates):
        row = _extended_feature_frame(history).loc[[date]]
        if row.isna().any(axis=1).any():
            raise ValueError(f"incomplete extended features for {date}")
        prediction = float(model.predict(row)[0])
        predictions.append(prediction)
        history.loc[date] = prediction
    return np.asarray(predictions, dtype="float64")


def extended_feature_backtest(series: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Backtest the extended HistGBM on the original Week 3 origins."""
    summaries, residuals = [], []
    for name, s in series.items():
        for horizon in fu.HORIZONS:
            summary, residual = fu.backtest_series(
                s,
                horizon,
                models={"HistGBM_Extended": forecast_histgbm_extended},
                origins=fu.make_origins(s, horizon),
            )
            summaries.append(summary)
            residuals.append(residual)
    return pd.concat(summaries, ignore_index=True), pd.concat(residuals, ignore_index=True)


# ---------------------------------------------------------------------------
# Experiment C — prediction interval calibration
# ---------------------------------------------------------------------------
def winkler_score(residual: np.ndarray, lower: float, upper: float, level: float) -> float:
    """Winkler score for residuals r = actual - forecast (lower is better)."""
    r = np.asarray(residual, dtype="float64")
    alpha = 1 - level
    width = upper - lower
    penalty = np.where(r < lower, (2 / alpha) * (lower - r), 0.0)
    penalty += np.where(r > upper, (2 / alpha) * (r - upper), 0.0)
    return float(np.mean(width + penalty))


def _quantile_pair(residuals: np.ndarray, level: float) -> tuple[float, float]:
    alpha = (1 - level) / 2
    return float(np.quantile(residuals, alpha)), float(np.quantile(residuals, 1 - alpha))


def calibrate_interval(
    calibration_residuals: pd.DataFrame,
    transport: str,
    model: str,
    horizon: int,
    level: float,
    method: str,
) -> tuple[float, float]:
    """Return additive (lower, upper) shifts using only calibration residuals."""
    sub = calibration_residuals[
        (calibration_residuals["transport"] == transport)
        & (calibration_residuals["model"] == model)
        & (calibration_residuals["horizon"] == horizon)
    ]["residual"].dropna().to_numpy()
    if len(sub) < 10:
        return (0.0, 0.0)

    pooled = _quantile_pair(sub, level)
    if method == "pooled":
        return pooled

    if method == "rolling_recent":
        group = calibration_residuals[
            (calibration_residuals["transport"] == transport)
            & (calibration_residuals["model"] == model)
            & (calibration_residuals["horizon"] == horizon)
        ]
        recent_origins = sorted(group["origin"].unique())[-2:]
        recent = group[group["origin"].isin(recent_origins)]["residual"].dropna().to_numpy()
        return _quantile_pair(recent, level) if len(recent) >= 10 else pooled

    if method == "horizon_step":
        shifts = []
        for step, group in calibration_residuals[
            (calibration_residuals["transport"] == transport)
            & (calibration_residuals["model"] == model)
            & (calibration_residuals["horizon"] == horizon)
        ].groupby("step"):
            values = group["residual"].dropna().to_numpy()
            if len(values) >= 5:
                lower, upper = _quantile_pair(values, level)
                shifts.append((0.7 * lower + 0.3 * pooled[0], 0.7 * upper + 0.3 * pooled[1]))
        if not shifts:
            return pooled
        return float(np.mean([s[0] for s in shifts])), float(np.mean([s[1] for s in shifts]))

    if method == "conformal_scaled":
        origins = sorted(calibration_residuals["origin"].unique())
        recent = calibration_residuals[
            (calibration_residuals["transport"] == transport)
            & (calibration_residuals["model"] == model)
            & (calibration_residuals["horizon"] == horizon)
            & (calibration_residuals["origin"].isin(origins[-2:]))
        ]["residual"].dropna().to_numpy()
        if len(recent) < 10:
            return pooled
        scale = np.clip(np.mean(np.abs(recent)) / np.mean(np.abs(sub)), 0.5, 2.0)
        return pooled[0] * scale, pooled[1] * scale

    raise ValueError(f"unknown calibration method: {method}")


def evaluate_interval_methods(
    residuals: pd.DataFrame,
    methods=("pooled", "horizon_step", "rolling_recent", "conformal_scaled"),
    levels=LEVELS,
) -> pd.DataFrame:
    """Nested rolling-origin evaluation; no final test outcomes are used."""
    rows = []
    for (transport, model, horizon), group in residuals.groupby(["transport", "model", "horizon"]):
        ordered_origins = sorted(group["origin"].unique())
        for origin in ordered_origins:
            calibration = group[group["origin"] < origin]
            evaluation = group[group["origin"] == origin]
            if len(calibration) < 10 or evaluation.empty:
                continue
            for level in levels:
                for method in methods:
                    lower, upper = calibrate_interval(calibration, transport, model, horizon, level, method)
                    errors = evaluation["residual"].to_numpy(dtype="float64")
                    coverage = float(np.mean((errors >= lower) & (errors <= upper)))
                    width = upper - lower
                    rows.append(
                        {
                            "stage": "nested_backtest",
                            "transport": transport,
                            "model": model,
                            "horizon": int(horizon),
                            "level": level,
                            "method": method,
                            "coverage": coverage,
                            "width_mean": float(width),
                            "width_median": float(width),
                            "winkler": winkler_score(errors, lower, upper, level),
                        }
                    )
    return pd.DataFrame(rows)


def final_test_interval_evaluation(
    calibration_residuals: pd.DataFrame,
    test_residuals: pd.DataFrame,
    selected_method: dict[tuple[str, int], str],
    levels=LEVELS,
) -> pd.DataFrame:
    """Descriptive final-test evaluation after methods are fixed on backtests."""
    rows = []
    for (transport, model, horizon), group in test_residuals.groupby(["transport", "model", "horizon"]):
        for level in levels:
            method = selected_method[(transport, int(horizon), level)]
            lower, upper = calibrate_interval(calibration_residuals, transport, model, horizon, level, method)
            errors = group["residual"].to_numpy(dtype="float64")
            width = upper - lower
            rows.append(
                {
                    "stage": "final_test_descriptive",
                    "transport": transport,
                    "model": model,
                    "horizon": int(horizon),
                    "level": level,
                    "method": method,
                    "coverage": float(np.mean((errors >= lower) & (errors <= upper))),
                    "width_mean": float(width),
                    "width_median": float(width),
                    "winkler": winkler_score(errors, lower, upper, level),
                }
            )
    return pd.DataFrame(rows)


def choose_calibration_methods(nested: pd.DataFrame) -> dict[tuple[str, int], str]:
    """Pick method by nested backtest distance to nominal, then Winkler."""
    choices = {}
    for (transport, horizon, level), group in nested.groupby(["transport", "horizon", "level"]):
        best = None
        for method, sub in group.groupby("method"):
            coverage_gap = abs(sub["coverage"].mean() - level)
            score = (coverage_gap, sub["winkler"].mean())
            if best is None or score < best[0]:
                best = (score, method)
        choices[(transport, int(horizon), level)] = best[1]
    return choices


def test_residuals_for_reference(series: dict[str, pd.Series], reference: pd.DataFrame) -> pd.DataFrame:
    """Compute final-test residuals after all calibration choices are fixed."""
    rows = []
    for _, row in reference.iterrows():
        name, horizon, model_name = row["transport"], int(row["horizon"]), row["reference_model"]
        s = series[name]
        train, actual = s.iloc[:-horizon], s.iloc[-horizon:]
        prediction = fu.safe_forecast(fu.model_registry()[model_name](train, horizon, actual.index))
        for date, observed, predicted in zip(actual.index, actual.values, prediction):
            rows.append(
                {"transport": name, "model": model_name, "horizon": horizon,
                 "origin": train.index[-1], "date": date, "step": 1,
                 "residual": float(observed - predicted)}
            )
    frame = pd.DataFrame(rows)
    frame["step"] = frame.groupby(["transport", "model", "horizon"]).cumcount() + 1
    return frame


# ---------------------------------------------------------------------------
# Experiment D — robustness
# ---------------------------------------------------------------------------
def robustness_table(series: dict[str, pd.Series], reference: pd.DataFrame, backtest: pd.DataFrame) -> pd.DataFrame:
    """Summarise reference-model stability without modifying any observations."""
    rows = []
    for _, ref in reference.iterrows():
        name, horizon, model_name = ref["transport"], int(ref["horizon"]), ref["reference_model"]
        model_rows = backtest[
            (backtest["transport"] == name)
            & (backtest["model"] == model_name)
            & (backtest["horizon"] == horizon)
            & (backtest["status"] == "OK")
        ].copy()
        snaive = backtest[
            (backtest["transport"] == name)
            & (backtest["model"] == "SeasonalNaive")
            & (backtest["horizon"] == horizon)
            & (backtest["status"] == "OK")
        ].copy()
        # The CSV stores origins as strings; align the index with the datetime
        # origins used below, otherwise every comparison silently becomes NaN.
        snaive["origin"] = pd.to_datetime(snaive["origin"])
        snaive = snaive.set_index("origin")["MASE"]
        model_rows["origin"] = pd.to_datetime(model_rows["origin"])
        model_rows["vs_seasonal_naive"] = model_rows["MASE"] - model_rows["origin"].map(snaive)
        for _, row in model_rows.iterrows():
            origin = row["origin"]
            period = "early_covid" if origin < pd.Timestamp("2021-03-01") else (
                "recovery" if origin < pd.Timestamp("2023-01-01") else "recent"
            )
            season = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
                      6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}[origin.month]
            rows.append(
                {
                    "transport": name,
                    "horizon": horizon,
                    "model": model_name,
                    "origin": origin,
                    "period": period,
                    "season": season,
                    "MAE": row["MAE"],
                    "MASE": row["MASE"],
                    "MASE_std_across_origins": model_rows["MASE"].std(),
                    "worst_origin_MASE": model_rows["MASE"].max(),
                    "delta_vs_seasonal_naive": row["vs_seasonal_naive"],
                    "beat_seasonal_naive": bool(row["vs_seasonal_naive"] < 0),
                }
            )
    return pd.DataFrame(rows).sort_values(["transport", "horizon", "origin"]).reset_index(drop=True)
