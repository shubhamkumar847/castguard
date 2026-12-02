"""Exploratory point-scale regression experiment predicting continuous abs_error_mm.

LABEL: exploratory point-scale retrospective experiment; not operational skill.

Strict constraints:
- Predicts continuous abs_error_mm = abs(forecast_mm - observed_mm) at IMD/GEFS
  grid cell 26.5 N, 88.75 E.
- Uses ONLY forecast-time (t0) NOAA GEFSv12 c00 precipitation features and calendar
  season features. NEVER uses observed rainfall, forecast error, or future values.
- Chronological split by valid year (train 2010-2016, validation 2017, test 2018-2019).
- Compares against:
    1. training-set global median baseline (estimated on train only)
    2. month-specific median baseline (estimated on train only)
- Does NOT tune on the test set (2018-2019).
- Does NOT define a bust threshold, bust label, P(BUST), operational score, flood
  probability, or warning, and is completely separate from the synthetic API.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import pickle
import platform
import sys
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import scipy
import sklearn
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV_PATH = ROOT / "data/processed/point_dataset_v1_2010_2019_26.5N_88.75E.csv"
MODEL_ARTIFACT_PATH = ROOT / "model_artifacts/exploratory_lgbm_abs_error_v1.pkl"
REPORT_PATH = ROOT / "data/EXPLORATORY_MODEL_V1_REPORT.json"

SEED = 42
MIN_TRAIN_ROWS = 200
MIN_VAL_ROWS = 60
MIN_TEST_ROWS = 100

# Strict allowlist of forecast-time-only columns read from the CSV
ALLOWED_RAW_FEATURE_COLUMNS = [
    "forecast_mm",
    "fcst_0_3h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "valid_month",
    "valid_day_of_year",
]

FORBIDDEN_FEATURE_COLUMNS = {
    "observed_mm",
    "signed_error_mm",
    "abs_error_mm",
    "bust_label",
    "p_bust",
}

MODEL_FEATURE_NAMES = [
    "forecast_mm",
    "fcst_0_3h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "valid_month",
    "doy_sin",
    "doy_cos",
]


def load_clean_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Clean dataset not found: {path}")
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    clean = [r for r in rows if r.get("included_in_modeling") == "true"]
    return clean


def build_feature_matrix(rows: list[dict[str, Any]]) -> np.ndarray:
    # Explicit causality guard
    overlap = FORBIDDEN_FEATURE_COLUMNS.intersection(ALLOWED_RAW_FEATURE_COLUMNS)
    if overlap:
        raise AssertionError(f"Causality violation: forbidden columns in feature list: {overlap}")

    feats = []
    for r in rows:
        doy = float(r["valid_day_of_year"])
        angle = 2.0 * math.pi * doy / 365.25
        feats.append(
            [
                float(r["forecast_mm"]),
                float(r["fcst_0_3h_mm"]),
                float(r["fcst_3_6h_mm"]),
                float(r["fcst_6_12h_mm"]),
                float(r["fcst_12_18h_mm"]),
                float(r["fcst_18_24h_mm"]),
                float(r["fcst_24_27h_mm"]),
                float(r["valid_month"]),
                math.sin(angle),
                math.cos(angle),
            ]
        )
    return np.asarray(feats, dtype=np.float64)


def bootstrap_mae_diff_ci(
    y_true: np.ndarray,
    pred_model: np.ndarray,
    pred_base: np.ndarray,
    n_boot: int = 2000,
    seed: int = SEED,
) -> dict[str, float]:
    """Bootstrap 95% CI for (MAE_model - MAE_baseline). Negative favors model."""
    rng = np.random.default_rng(seed)
    n = len(y_true)
    err_m = np.abs(y_true - pred_model)
    err_b = np.abs(y_true - pred_base)
    diffs = err_m - err_b
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = diffs[idx].mean(axis=1)
    return {
        "mean_diff_mm": round(float(diffs.mean()), 4),
        "ci95_low_mm": round(float(np.percentile(boot_means, 2.5)), 4),
        "ci95_high_mm": round(float(np.percentile(boot_means, 97.5)), 4),
    }


def eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "n": int(len(y_true)),
        "mae_mm": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "rmse_mm": round(float(root_mean_squared_error(y_true, y_pred)), 4),
        "median_abs_residual_mm": round(float(np.median(np.abs(y_true - y_pred))), 4),
    }


def run_experiment(csv_path: Path = CLEAN_CSV_PATH) -> dict[str, Any]:
    rows = load_clean_rows(csv_path)
    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "validation"]
    test_rows = [r for r in rows if r["split"] == "test"]

    if len(train_rows) < MIN_TRAIN_ROWS or len(val_rows) < MIN_VAL_ROWS or len(test_rows) < MIN_TEST_ROWS:
        raise RuntimeError(
            f"Dataset inadequate for exploratory modeling: "
            f"train={len(train_rows)}, val={len(val_rows)}, test={len(test_rows)}"
        )

    # Chronological integrity assertion
    assert max(int(r["valid_year"]) for r in train_rows) < min(int(r["valid_year"]) for r in val_rows)
    assert max(int(r["valid_year"]) for r in val_rows) < min(int(r["valid_year"]) for r in test_rows)

    X_train = build_feature_matrix(train_rows)
    y_train = np.asarray([float(r["abs_error_mm"]) for r in train_rows], dtype=np.float64)
    m_train = np.asarray([int(r["valid_month"]) for r in train_rows], dtype=int)

    X_val = build_feature_matrix(val_rows)
    y_val = np.asarray([float(r["abs_error_mm"]) for r in val_rows], dtype=np.float64)
    m_val = np.asarray([int(r["valid_month"]) for r in val_rows], dtype=int)

    X_test = build_feature_matrix(test_rows)
    y_test = np.asarray([float(r["abs_error_mm"]) for r in test_rows], dtype=np.float64)
    m_test = np.asarray([int(r["valid_month"]) for r in test_rows], dtype=int)

    # Baseline 1: Global training-set median absolute error
    global_median = float(np.median(y_train))
    b1_val = np.full_like(y_val, global_median)
    b1_test = np.full_like(y_test, global_median)

    # Baseline 2: Month-specific training-set median absolute error (train only)
    month_medians: dict[int, float] = {}
    for mo in sorted(set(m_train.tolist())):
        month_medians[mo] = float(np.median(y_train[m_train == mo]))
    b2_val = np.asarray([month_medians.get(int(m), global_median) for m in m_val], dtype=np.float64)
    b2_test = np.asarray([month_medians.get(int(m), global_median) for m in m_test], dtype=np.float64)

    # Exploratory LightGBM L1 regressor (aligned with MAE objective).
    # Select tree count using ONLY the 2017 validation split (never touching 2018-2019 test).
    candidate_n_estimators = [25, 50, 75, 100, 150, 200]
    val_sweep: list[dict[str, Any]] = []
    best_model = None
    best_val_mae = float("inf")
    best_n_est = None

    base_params = {
        "objective": "regression_l1",
        "learning_rate": 0.05,
        "num_leaves": 7,
        "max_depth": 3,
        "min_child_samples": 25,
        "subsample": 0.8,
        "subsample_freq": 1,
        "colsample_bytree": 0.8,
        "reg_alpha": 1.0,
        "reg_lambda": 1.0,
        "random_state": SEED,
        "n_jobs": 1,
        "verbose": -1,
    }

    for n_est in candidate_n_estimators:
        model = lgb.LGBMRegressor(n_estimators=n_est, **base_params)
        model.fit(X_train, y_train)
        pred_val = np.clip(model.predict(X_val), 0.0, None)
        v_mae = float(mean_absolute_error(y_val, pred_val))
        val_sweep.append({"n_estimators": n_est, "val_mae_mm": round(v_mae, 4)})
        if v_mae < best_val_mae:
            best_val_mae = v_mae
            best_model = model
            best_n_est = n_est

    assert best_model is not None and best_n_est is not None

    # Evaluate selected model on train, validation, and untouched test split
    pred_train = np.clip(best_model.predict(X_train), 0.0, None)
    pred_val = np.clip(best_model.predict(X_val), 0.0, None)
    pred_test = np.clip(best_model.predict(X_test), 0.0, None)

    b1_test_metrics = eval_metrics(y_test, b1_test)
    b2_test_metrics = eval_metrics(y_test, b2_test)
    lgb_test_metrics = eval_metrics(y_test, pred_test)

    beats_global_median = lgb_test_metrics["mae_mm"] < b1_test_metrics["mae_mm"]
    beats_month_median = lgb_test_metrics["mae_mm"] < b2_test_metrics["mae_mm"]

    # Monthly slice breakdown on test set
    test_by_month: dict[str, dict[str, Any]] = {}
    for mo in (6, 7, 8, 9):
        mask = m_test == mo
        if mask.any():
            test_by_month[str(mo)] = {
                "n": int(mask.sum()),
                "global_median_mae_mm": round(float(mean_absolute_error(y_test[mask], b1_test[mask])), 4),
                "month_median_mae_mm": round(float(mean_absolute_error(y_test[mask], b2_test[mask])), 4),
                "lgbm_mae_mm": round(float(mean_absolute_error(y_test[mask], pred_test[mask])), 4),
            }

    # Feature importances (split count and gain)
    importances = {
        name: {
            "split_count": int(sc),
            "gain": round(float(gn), 4),
        }
        for name, sc, gn in zip(
            MODEL_FEATURE_NAMES,
            best_model.booster_.feature_importance(importance_type="split"),
            best_model.booster_.feature_importance(importance_type="gain"),
        )
    }

    # Save local gitignored model artifact
    MODEL_ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MODEL_ARTIFACT_PATH.open("wb") as f:
        pickle.dump(
            {
                "experiment_label": "exploratory point-scale retrospective experiment; not operational skill",
                "feature_names": MODEL_FEATURE_NAMES,
                "model": best_model,
                "global_median_train": global_median,
                "month_medians_train": month_medians,
                "seed": SEED,
            },
            f,
        )

    report = {
        "report_version": "1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "experiment_label": "exploratory point-scale retrospective experiment; not operational skill",
        "scope_guards": {
            "point_scale_only": True,
            "grid_point": {"lat": 26.5, "lon": 88.75},
            "target": "abs_error_mm = abs(forecast_mm - observed_mm)",
            "bust_threshold_defined": False,
            "bust_label": None,
            "p_bust": None,
            "integrated_into_synthetic_api": False,
            "tuned_on_test_set": False,
            "forecast_time_features_only": True,
        },
        "environment": {
            "python": platform.python_version(),
            "lightgbm": lgb.__version__,
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "seed": SEED,
        },
        "features": MODEL_FEATURE_NAMES,
        "splits": {
            "train_2010_2016": len(train_rows),
            "validation_2017": len(val_rows),
            "test_2018_2019": len(test_rows),
        },
        "baselines_fitted_on_train_only": {
            "global_median_abs_error_mm": round(global_median, 4),
            "month_medians_abs_error_mm": {str(k): round(v, 4) for k, v in month_medians.items()},
        },
        "model_config": {
            "model_class": "lightgbm.LGBMRegressor",
            "selected_n_estimators_by_val_mae": best_n_est,
            "params": base_params,
            "validation_sweep": val_sweep,
        },
        "metrics_validation_2017": {
            "baseline_global_median": eval_metrics(y_val, b1_val),
            "baseline_month_median": eval_metrics(y_val, b2_val),
            "lgbm_l1": eval_metrics(y_val, pred_val),
        },
        "metrics_test_2018_2019_untouched": {
            "baseline_global_median": b1_test_metrics,
            "baseline_month_median": b2_test_metrics,
            "lgbm_l1": lgb_test_metrics,
        },
        "test_comparison_summary": {
            "beats_global_median_on_test_mae": beats_global_median,
            "beats_month_median_on_test_mae": beats_month_median,
            "delta_mae_vs_global_median_mm": round(lgb_test_metrics["mae_mm"] - b1_test_metrics["mae_mm"], 4),
            "delta_mae_vs_month_median_mm": round(lgb_test_metrics["mae_mm"] - b2_test_metrics["mae_mm"], 4),
            "bootstrap_95ci_vs_global_median": bootstrap_mae_diff_ci(y_test, pred_test, b1_test),
            "bootstrap_95ci_vs_month_median": bootstrap_mae_diff_ci(y_test, pred_test, b2_test),
            "verdict": (
                "Exploratory LightGBM L1 achieved lower test MAE than both train-only median baselines "
                "(exploratory point-scale retrospective experiment; not operational skill)."
                if (beats_global_median and beats_month_median)
                else "Exploratory LightGBM L1 did NOT beat both train-only median baselines on the untouched test set "
                "(exploratory point-scale retrospective experiment; not operational skill)."
            ),
        },
        "test_mae_by_month": test_by_month,
        "metrics_train_diagnostic_only": eval_metrics(y_train, pred_train),
        "feature_importances": importances,
        "local_gitignored_model_artifact": str(MODEL_ARTIFACT_PATH.relative_to(ROOT)).replace("\\", "/"),
    }

    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


def main() -> int:
    run_experiment()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
