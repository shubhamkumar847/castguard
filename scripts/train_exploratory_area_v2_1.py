"""Local-only upgraded exploratory regression & CQR experiment (v2.1) on area-based dataset v2 (25 sub-basins).

EXPERIMENT LABEL:
  exploratory area-scale retrospective rainfall error-estimation experiment (v2.1);
  offline research-only; NOT operational skill; NOT flood prediction; NOT P(BUST);
  NOT an advisory or warning service.

Upgrades over v2 (selected strictly via 4-year expanding-window chronological CV on 2014-2017;
2018-2019 was NEVER used for feature selection, tuning, or CQR calibration):
  1. Same-issue-time (t0) 25-basin synoptic & 4-neighbor forecast context + single-basin
     intensity/peaking structural features (39 strictly causal features via scripts/area_v2_features.py).
  2. Multi-seed LightGBM L1 (5 seeds) + HistGradientBoosting L1 (50/50 ensemble), wrapped in
     portable sklearn TransformedTargetRegressor enforcing nonnegative predictions (>= 0.0).
  3. Tougher per-area forecast-amount L1 linear baseline (50 train-only params: a_k + b_k * forecast_mm).
  4. Split Conformalized Quantile Regression (CQR) for 80% and 90% coverage intervals of continuous
     abs_error_mm, calibrated strictly on validation (2017). Explicitly distinguished from P(BUST)
     probability calibration; zero bust thresholds invented.
  5. Verified training-only (2010-2016) OOD bounds saved inside the artifact for P8 ABSTAIN guards.

Tracked script / local gitignored outputs (v1 and v2 artifacts remain untouched):
  - Script: scripts/train_exploratory_area_v2_1.py (tracked code only)
  - Model:  model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl (local, gitignored)
  - Report: data/processed/EXPLORATORY_MODEL_V2_1_REPORT.json (local, gitignored)
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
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
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from area_v2_features import (  # noqa: E402
    AREA_CODE_FEATURE_INDEX,
    FORBIDDEN_POST_T0_FIELDS,
    MODEL_V2_1_FEATURE_NAMES,
    REQUIRED_FORECAST_INPUT_FIELDS,
    build_v2_1_feature_matrix,
    compute_neighbor_graph,
    make_nonnegative_regressor,
)
from train_exploratory_area_v2 import (  # noqa: E402
    date_block_bootstrap_diff_ci,
    eval_error_metrics,
    fit_forecast_binned_median,
    fit_l1_linear_1d,
    predict_forecast_binned_median,
    sha256_file,
)

V2_CSV_PATH = ROOT / "data/processed/area_dataset_v2_2010_2019_25subbasins.csv"
V2_MANIFEST_PATH = ROOT / "data/processed/area_manifest_v2_25subbasins.json"
MODEL_OUT_PATH = ROOT / "model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl"
REPORT_OUT_PATH = ROOT / "data/processed/EXPLORATORY_MODEL_V2_1_REPORT.json"

MODEL_VERSION = "exploratory_area_abs_error_v2_1"
SEEDS = [42, 59, 76, 93, 110]
HGB_SEED = 42
BLEND_WEIGHT_LGBM = 0.5
BLEND_WEIGHT_HGB = 0.5
EXPANDING_CV_VAL_YEARS = (2014, 2015, 2016, 2017)

# Pre-selected strictly from 4-year expanding-window CV (2014-2017)
LGBM_POINT_PARAMS: dict[str, Any] = {
    "objective": "regression_l1",
    "n_estimators": 250,
    "learning_rate": 0.04,
    "num_leaves": 15,
    "max_depth": 4,
    "min_child_samples": 50,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.75,
    "reg_alpha": 1.0,
    "reg_lambda": 3.0,
    "n_jobs": 1,
    "verbose": -1,
}

HGB_POINT_PARAMS: dict[str, Any] = {
    "loss": "absolute_error",
    "max_iter": 300,
    "learning_rate": 0.03,
    "max_leaf_nodes": 15,
    "max_depth": 5,
    "min_samples_leaf": 60,
    "l2_regularization": 5.0,
    "categorical_features": [AREA_CODE_FEATURE_INDEX],
    "random_state": HGB_SEED,
}

LGBM_QUANTILE_PARAMS: dict[str, Any] = {
    "n_estimators": 250,
    "learning_rate": 0.04,
    "num_leaves": 15,
    "max_depth": 4,
    "min_child_samples": 50,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.75,
    "reg_alpha": 1.0,
    "reg_lambda": 3.0,
    "n_jobs": 1,
    "verbose": -1,
}


def count_categorical_eq_splits(lgb_booster: lgb.Booster, feature_index: int) -> int:
    """Count genuine categorical '==' splits on feature_index in a fitted LightGBM booster."""
    dump = lgb_booster.dump_model()

    def _walk(node: dict[str, Any]) -> int:
        if "split_feature" not in node:
            return 0
        c = 1 if (node["split_feature"] == feature_index and node.get("decision_type") == "==") else 0
        return c + _walk(node["left_child"]) + _walk(node["right_child"])

    return sum(_walk(tree["tree_structure"]) for tree in dump["tree_info"])


def fit_per_area_l1_linear(
    f_train: np.ndarray,
    y_train: np.ndarray,
    area_train: list[str],
    area_ids: list[str],
) -> dict[str, tuple[float, float]]:
    """Fit separate L1 linear baseline clip(a_k + b_k * forecast_mm, 0, inf) per area strictly on train."""
    a_arr = np.asarray(area_train)
    params: dict[str, tuple[float, float]] = {}
    for aid in area_ids:
        mk = a_arr == aid
        params[aid] = fit_l1_linear_1d(f_train[mk], y_train[mk])
    return params


def predict_per_area_l1_linear(
    f_vals: np.ndarray,
    area_vals: list[str],
    params: dict[str, tuple[float, float]],
) -> np.ndarray:
    out = np.empty(len(f_vals), dtype=np.float64)
    for idx, (fv, aid) in enumerate(zip(f_vals, area_vals)):
        a, b = params[aid]
        out[idx] = max(0.0, a + b * float(fv))
    return out


def fit_v2_1_point_ensemble(X_train: np.ndarray, y_train: np.ndarray) -> dict[str, Any]:
    """Fit 5-seed LightGBM L1 + HistGradientBoosting L1 ensemble wrapped for nonnegativity."""
    lgbm_wrappers = []
    for sd in SEEDS:
        est = lgb.LGBMRegressor(random_state=sd, **LGBM_POINT_PARAMS)
        wrap = make_nonnegative_regressor(est)
        wrap.fit(X_train, y_train, categorical_feature=[AREA_CODE_FEATURE_INDEX])
        lgbm_wrappers.append(wrap)

    hgb_est = HistGradientBoostingRegressor(**HGB_POINT_PARAMS)
    hgb_wrap = make_nonnegative_regressor(hgb_est)
    hgb_wrap.fit(X_train, y_train)

    return {
        "lgbm_seeds": lgbm_wrappers,
        "hgb": hgb_wrap,
        "weights": {"lgbm_mean": BLEND_WEIGHT_LGBM, "hgb": BLEND_WEIGHT_HGB},
    }


def predict_v2_1_point_ensemble(point_estimators: dict[str, Any], X: np.ndarray) -> np.ndarray:
    lgb_preds = [m.predict(X) for m in point_estimators["lgbm_seeds"]]
    p_lgb = np.mean(lgb_preds, axis=0)
    p_hgb = point_estimators["hgb"].predict(X)
    w_lgb = float(point_estimators["weights"]["lgbm_mean"])
    w_hgb = float(point_estimators["weights"]["hgb"])
    return np.clip(w_lgb * p_lgb + w_hgb * p_hgb, 0.0, None)


def fit_and_calibrate_cqr(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_cal: np.ndarray,
    y_cal: np.ndarray,
    alpha_level: float,
    q_low: float,
    q_high: float,
    seed: int = 42,
) -> dict[str, Any]:
    """Fit quantile models strictly on train and compute split-CQR adjustment strictly on cal."""
    m_lo = make_nonnegative_regressor(
        lgb.LGBMRegressor(objective="quantile", alpha=q_low, random_state=seed, **LGBM_QUANTILE_PARAMS)
    )
    m_hi = make_nonnegative_regressor(
        lgb.LGBMRegressor(objective="quantile", alpha=q_high, random_state=seed + 1, **LGBM_QUANTILE_PARAMS)
    )
    m_lo.fit(X_train, y_train, categorical_feature=[AREA_CODE_FEATURE_INDEX])
    m_hi.fit(X_train, y_train, categorical_feature=[AREA_CODE_FEATURE_INDEX])

    lo_cal = np.clip(m_lo.predict(X_cal), 0.0, None)
    hi_cal = np.maximum(lo_cal, np.clip(m_hi.predict(X_cal), 0.0, None))
    scores = np.maximum(lo_cal - y_cal, y_cal - hi_cal)
    n_cal = len(scores)
    q_level = min(1.0, math.ceil((1.0 - alpha_level) * (n_cal + 1)) / n_cal)
    q_corr = float(np.quantile(scores, q_level, method="higher"))

    return {
        "nominal_coverage": round(1.0 - alpha_level, 4),
        "alpha_level": alpha_level,
        "q_low_alpha": q_low,
        "q_high_alpha": q_high,
        "model_low": m_lo,
        "model_high": m_hi,
        "q_corr_mm": q_corr,
        "n_cal_rows": n_cal,
        "raw_cal_coverage": round(float(np.mean((y_cal >= lo_cal) & (y_cal <= hi_cal))), 4),
    }


def predict_cqr_interval(
    cqr_bundle: dict[str, Any],
    X: np.ndarray,
    point_pred: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Predict nonnegative, non-crossing CQR interval [lo, hi] enclosing point_pred."""
    q_corr = float(cqr_bundle["q_corr_mm"])
    raw_lo = np.clip(cqr_bundle["model_low"].predict(X), 0.0, None)
    raw_hi = np.maximum(raw_lo, np.clip(cqr_bundle["model_high"].predict(X), 0.0, None))
    lo = np.clip(raw_lo - q_corr, 0.0, None)
    hi = np.maximum(lo, raw_hi + q_corr)
    # Enforce monotonic ordering 0 <= lo <= point_pred <= hi (only widens if crossing occurs)
    lo = np.minimum(lo, point_pred)
    hi = np.maximum(hi, point_pred)
    return lo, hi


def evaluate_cqr(
    y_true: np.ndarray,
    lo: np.ndarray,
    hi: np.ndarray,
    f_vals: np.ndarray,
) -> dict[str, Any]:
    covered = (y_true >= lo) & (y_true <= hi)
    widths = hi - lo
    bins = [
        ("lt_2mm", f_vals < 2.0),
        ("2_to_10mm", (f_vals >= 2.0) & (f_vals < 10.0)),
        ("10_to_25mm", (f_vals >= 10.0) & (f_vals < 25.0)),
        ("ge_25mm", f_vals >= 25.0),
    ]
    by_intensity = {}
    for label, mk in bins:
        if int(mk.sum()) > 0:
            by_intensity[label] = {
                "n_rows": int(mk.sum()),
                "empirical_coverage": round(float(np.mean(covered[mk])), 4),
                "mean_width_mm": round(float(np.mean(widths[mk])), 4),
                "median_width_mm": round(float(np.median(widths[mk])), 4),
            }
    return {
        "n_rows": int(len(y_true)),
        "empirical_coverage": round(float(np.mean(covered)), 4),
        "mean_width_mm": round(float(np.mean(widths)), 4),
        "median_width_mm": round(float(np.median(widths)), 4),
        "by_forecast_intensity": by_intensity,
    }


def compute_training_only_ood_bounds(
    train_rows: list[dict[str, str]],
    area_ids: list[str],
) -> dict[str, Any]:
    """Compute verified training-only (2010-2016) upper bounds for P8 OOD abstention checks."""
    fc_all = np.asarray([float(r["forecast_mm"]) for r in train_rows], dtype=np.float64)
    fmax_all = np.asarray([float(r["fcst_cell_max_mm"]) for r in train_rows], dtype=np.float64)
    fstd_all = np.asarray([float(r["fcst_cell_std_mm"]) for r in train_rows], dtype=np.float64)
    area_arr = np.asarray([r["area_id"] for r in train_rows])

    per_area: dict[str, dict[str, float]] = {}
    for aid in area_ids:
        mk = area_arr == aid
        fa = fc_all[mk]
        fma = fmax_all[mk]
        per_area[aid] = {
            "forecast_mm_train_max": round(float(np.max(fa)), 6),
            "forecast_mm_train_p999": round(float(np.quantile(fa, 0.999)), 6),
            "fcst_cell_max_mm_train_max": round(float(np.max(fma)), 6),
        }

    return {
        "computed_on_split": "train_2010_2016_only",
        "n_train_rows": len(train_rows),
        "global_forecast_mm_train_max": round(float(np.max(fc_all)), 6),
        "global_forecast_mm_train_p999": round(float(np.quantile(fc_all, 0.999)), 6),
        "global_fcst_cell_max_mm_train_max": round(float(np.max(fmax_all)), 6),
        "global_fcst_cell_std_mm_train_max": round(float(np.max(fstd_all)), 6),
        "per_area_bounds": per_area,
    }


def run_v2_1_experiment() -> dict[str, Any]:
    if not V2_CSV_PATH.exists():
        raise FileNotFoundError(f"v2 CSV missing: {V2_CSV_PATH}")

    v2_sha256 = sha256_file(V2_CSV_PATH)
    manifest = json.loads(V2_MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest_sha256 = sha256_file(V2_MANIFEST_PATH)

    with V2_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("included_in_modeling") == "true"]

    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "validation"]
    test_rows = [r for r in rows if r["split"] == "test"]
    dev_rows = [r for r in rows if int(r["valid_year"]) <= 2017]

    train_dates = {r["valid_date_imd"] for r in train_rows}
    val_dates = {r["valid_date_imd"] for r in val_rows}
    test_dates = {r["valid_date_imd"] for r in test_rows}
    assert not (train_dates & val_dates) and not (train_dates & test_dates) and not (val_dates & test_dates)
    assert max(int(r["valid_year"]) for r in train_rows) == 2016
    assert {int(r["valid_year"]) for r in val_rows} == {2017}
    assert {int(r["valid_year"]) for r in test_rows} == {2018, 2019}

    area_ids = [a["area_id"] for a in manifest["areas"]]
    area_to_code = {aid: i for i, aid in enumerate(area_ids)}
    area_metadata = {
        a["area_id"]: {
            "area_id": a["area_id"],
            "hybas_id": a["hybas_id"],
            "hydrobasins_level": a["hydrobasins_level"],
            "region_group": a["region_group"],
            "area_label": a["area_label"],
            "polygon_area_km2": a["polygon_area_km2"],
            "imd_valid_cells": a["imd_valid_cells"],
            "imd_valid_fraction": a["imd_valid_fraction"],
            "centroid_lat": a["centroid_lat"],
            "centroid_lon": a["centroid_lon"],
        }
        for a in manifest["areas"]
    }
    neighbor_graph = compute_neighbor_graph(area_metadata, k=4)

    # Build strictly t0 39-feature matrices per split (grouped strictly by valid_date_imd; zero cross-date leakage)
    X_tr = build_v2_1_feature_matrix(train_rows, area_metadata, area_to_code, neighbor_graph)
    y_tr = np.asarray([float(r["abs_error_mm"]) for r in train_rows], dtype=np.float64)
    f_tr = X_tr[:, 0]
    m_tr = np.asarray([int(r["valid_month"]) for r in train_rows], dtype=int)
    a_tr = [r["area_id"] for r in train_rows]

    X_va = build_v2_1_feature_matrix(val_rows, area_metadata, area_to_code, neighbor_graph)
    y_va = np.asarray([float(r["abs_error_mm"]) for r in val_rows], dtype=np.float64)
    f_va = X_va[:, 0]
    m_va = np.asarray([int(r["valid_month"]) for r in val_rows], dtype=int)
    a_va = [r["area_id"] for r in val_rows]

    X_te = build_v2_1_feature_matrix(test_rows, area_metadata, area_to_code, neighbor_graph)
    y_te = np.asarray([float(r["abs_error_mm"]) for r in test_rows], dtype=np.float64)
    f_te = X_te[:, 0]
    m_te = np.asarray([int(r["valid_month"]) for r in test_rows], dtype=int)
    a_te = [r["area_id"] for r in test_rows]
    yr_te = np.asarray([int(r["valid_year"]) for r in test_rows], dtype=int)

    # --- 1. Strictly Out-Of-Time 4-Year Expanding-Window CV (2014-2017 ONLY; 2018-2019 UNTOUCHED) ---
    X_dev = build_v2_1_feature_matrix(dev_rows, area_metadata, area_to_code, neighbor_graph)
    y_dev = np.asarray([float(r["abs_error_mm"]) for r in dev_rows], dtype=np.float64)
    yrs_dev = np.asarray([int(r["valid_year"]) for r in dev_rows], dtype=int)
    a_dev = [r["area_id"] for r in dev_rows]
    f_dev = X_dev[:, 0]

    expanding_cv: dict[str, dict[str, Any]] = {
        "global_fcst_l1_linear": {"by_year": {}},
        "per_area_fcst_l1_linear": {"by_year": {}},
        "v2_base19_lgbm_l1": {"by_year": {}},
        "v2_1_39f_5seed_lgbm_l1": {"by_year": {}},
        "v2_1_39f_hgb_l1": {"by_year": {}},
        "v2_1_39f_blend_lgbm_hgb": {"by_year": {}},
    }
    for vy in EXPANDING_CV_VAL_YEARS:
        tr_m = yrs_dev < vy
        va_m = yrs_dev == vy
        a_tr_cv = [a_dev[i] for i in range(len(a_dev)) if tr_m[i]]
        a_va_cv = [a_dev[i] for i in range(len(a_dev)) if va_m[i]]

        ga, gb = fit_l1_linear_1d(f_dev[tr_m], y_dev[tr_m])
        p_glin = np.clip(ga + gb * f_dev[va_m], 0.0, None)

        pa_params = fit_per_area_l1_linear(f_dev[tr_m], y_dev[tr_m], a_tr_cv, area_ids)
        p_palin = predict_per_area_l1_linear(f_dev[va_m], a_va_cv, pa_params)

        # Reference v2 base19 LGBM config (l15_d4_e200 as selected in v2)
        m_v2 = make_nonnegative_regressor(
            lgb.LGBMRegressor(
                objective="regression_l1",
                n_estimators=200,
                learning_rate=0.05,
                num_leaves=15,
                max_depth=4,
                min_child_samples=40,
                subsample=0.8,
                subsample_freq=1,
                colsample_bytree=0.8,
                reg_alpha=1.0,
                reg_lambda=2.0,
                random_state=42,
                n_jobs=1,
                verbose=-1,
            )
        )
        m_v2.fit(X_dev[tr_m, :19], y_dev[tr_m], categorical_feature=[AREA_CODE_FEATURE_INDEX])
        p_v2 = m_v2.predict(X_dev[va_m, :19])

        ens_cv = fit_v2_1_point_ensemble(X_dev[tr_m], y_dev[tr_m])
        p_lgb5 = np.mean([m.predict(X_dev[va_m]) for m in ens_cv["lgbm_seeds"]], axis=0)
        p_hgb = ens_cv["hgb"].predict(X_dev[va_m])
        p_bld = predict_v2_1_point_ensemble(ens_cv, X_dev[va_m])

        for key, pred in (
            ("global_fcst_l1_linear", p_glin),
            ("per_area_fcst_l1_linear", p_palin),
            ("v2_base19_lgbm_l1", p_v2),
            ("v2_1_39f_5seed_lgbm_l1", p_lgb5),
            ("v2_1_39f_hgb_l1", p_hgb),
            ("v2_1_39f_blend_lgbm_hgb", p_bld),
        ):
            expanding_cv[key]["by_year"][str(vy)] = round(float(mean_absolute_error(y_dev[va_m], pred)), 4)

    for key in expanding_cv:
        vals = list(expanding_cv[key]["by_year"].values())
        expanding_cv[key]["mean_mae_mm"] = round(float(np.mean(vals)), 4)

    # Also validate CQR strictly inside dev (cal=2015->eval=2016 and cal=2016->eval=2017)
    dev_cqr_checks: dict[str, Any] = {}
    for tr_end, ca_yr, ev_yr in ((2014, 2015, 2016), (2015, 2016, 2017)):
        tr_m, ca_m, ev_m = yrs_dev <= tr_end, yrs_dev == ca_yr, yrs_dev == ev_yr
        ens_dev = fit_v2_1_point_ensemble(X_dev[tr_m], y_dev[tr_m])
        pt_ev = predict_v2_1_point_ensemble(ens_dev, X_dev[ev_m])
        c80 = fit_and_calibrate_cqr(X_dev[tr_m], y_dev[tr_m], X_dev[ca_m], y_dev[ca_m], 0.20, 0.10, 0.90)
        c90 = fit_and_calibrate_cqr(X_dev[tr_m], y_dev[tr_m], X_dev[ca_m], y_dev[ca_m], 0.10, 0.05, 0.95)
        lo80, hi80 = predict_cqr_interval(c80, X_dev[ev_m], pt_ev)
        lo90, hi90 = predict_cqr_interval(c90, X_dev[ev_m], pt_ev)
        lo90 = np.minimum(lo90, lo80)
        hi90 = np.maximum(hi90, hi80)
        dev_cqr_checks[f"cal_{ca_yr}_eval_{ev_yr}"] = {
            "cqr_80": {"q_corr_mm": round(c80["q_corr_mm"], 4), **evaluate_cqr(y_dev[ev_m], lo80, hi80, f_dev[ev_m])},
            "cqr_90": {"q_corr_mm": round(c90["q_corr_mm"], 4), **evaluate_cqr(y_dev[ev_m], lo90, hi90, f_dev[ev_m])},
        }

    # --- 2. Training-Only Baselines (2010-2016) ---
    g_med = float(np.median(y_tr))
    b_global_va = np.full_like(y_va, g_med)
    b_global_te = np.full_like(y_te, g_med)

    month_meds = {mo: float(np.median(y_tr[m_tr == mo])) for mo in (6, 7, 8, 9)}
    b_month_va = np.asarray([month_meds[m] for m in m_va], dtype=np.float64)
    b_month_te = np.asarray([month_meds[m] for m in m_te], dtype=np.float64)

    a_tr_arr = np.asarray(a_tr)
    area_meds = {aid: float(np.median(y_tr[a_tr_arr == aid])) for aid in area_ids}
    b_area_va = np.asarray([area_meds[aid] for aid in a_va], dtype=np.float64)
    b_area_te = np.asarray([area_meds[aid] for aid in a_te], dtype=np.float64)

    area_month_meds: dict[tuple[str, int], float] = {}
    for aid in area_ids:
        for mo in (6, 7, 8, 9):
            mk = (a_tr_arr == aid) & (m_tr == mo)
            area_month_meds[(aid, mo)] = float(np.median(y_tr[mk])) if mk.any() else area_meds[aid]
    b_am_va = np.asarray([area_month_meds[(aid, m)] for aid, m in zip(a_va, m_va)], dtype=np.float64)
    b_am_te = np.asarray([area_month_meds[(aid, m)] for aid, m in zip(a_te, m_te)], dtype=np.float64)

    fcst_a, fcst_b = fit_l1_linear_1d(f_tr, y_tr)
    b_flin_va = np.clip(fcst_a + fcst_b * f_va, 0.0, None)
    b_flin_te = np.clip(fcst_a + fcst_b * f_te, 0.0, None)

    per_area_lin_params = fit_per_area_l1_linear(f_tr, y_tr, a_tr, area_ids)
    b_palin_va = predict_per_area_l1_linear(f_va, a_va, per_area_lin_params)
    b_palin_te = predict_per_area_l1_linear(f_te, a_te, per_area_lin_params)

    f_edges, f_bin_meds = fit_forecast_binned_median(f_tr, y_tr, n_bins=10)
    b_fbin_va = predict_forecast_binned_median(f_va, f_edges, f_bin_meds)
    b_fbin_te = predict_forecast_binned_median(f_te, f_edges, f_bin_meds)

    # Exact v2 reference model on train(2010-2016) for paired comparison
    v2_ref_wrap = make_nonnegative_regressor(
        lgb.LGBMRegressor(
            objective="regression_l1",
            n_estimators=200,
            learning_rate=0.05,
            num_leaves=15,
            max_depth=4,
            min_child_samples=40,
            subsample=0.8,
            subsample_freq=1,
            colsample_bytree=0.8,
            reg_alpha=1.0,
            reg_lambda=2.0,
            random_state=42,
            n_jobs=1,
            verbose=-1,
        )
    )
    v2_ref_wrap.fit(X_tr[:, :19], y_tr, categorical_feature=[AREA_CODE_FEATURE_INDEX])
    p_v2_ref_va = v2_ref_wrap.predict(X_va[:, :19])
    p_v2_ref_te = v2_ref_wrap.predict(X_te[:, :19])

    # --- 3. Fit Final v2.1 Point Ensemble on train(2010-2016) & Calibrate CQR on val(2017) ---
    point_estimators = fit_v2_1_point_ensemble(X_tr, y_tr)
    pred_tr = predict_v2_1_point_ensemble(point_estimators, X_tr)
    pred_va = predict_v2_1_point_ensemble(point_estimators, X_va)
    pred_te = predict_v2_1_point_ensemble(point_estimators, X_te)
    assert float(pred_tr.min()) >= 0.0 and float(pred_va.min()) >= 0.0 and float(pred_te.min()) >= 0.0

    cqr_80 = fit_and_calibrate_cqr(X_tr, y_tr, X_va, y_va, alpha_level=0.20, q_low=0.10, q_high=0.90, seed=42)
    cqr_90 = fit_and_calibrate_cqr(X_tr, y_tr, X_va, y_va, alpha_level=0.10, q_low=0.05, q_high=0.95, seed=142)

    lo80_te, hi80_te = predict_cqr_interval(cqr_80, X_te, pred_te)
    lo90_te, hi90_te = predict_cqr_interval(cqr_90, X_te, pred_te)
    lo90_te = np.minimum(lo90_te, lo80_te)
    hi90_te = np.maximum(hi90_te, hi80_te)
    assert np.all(lo90_te >= 0.0) and np.all(lo90_te <= lo80_te) and np.all(lo80_te <= pred_te)
    assert np.all(pred_te <= hi80_te) and np.all(hi80_te <= hi90_te)

    # Verify genuine categorical '==' splits in ALL fitted LightGBM boosters
    cat_split_counts = {
        f"point_lgbm_seed_{sd}": count_categorical_eq_splits(w.regressor_.booster_, AREA_CODE_FEATURE_INDEX)
        for sd, w in zip(SEEDS, point_estimators["lgbm_seeds"])
    }
    cat_split_counts["cqr_80_lo"] = count_categorical_eq_splits(
        cqr_80["model_low"].regressor_.booster_, AREA_CODE_FEATURE_INDEX
    )
    cat_split_counts["cqr_80_hi"] = count_categorical_eq_splits(
        cqr_80["model_high"].regressor_.booster_, AREA_CODE_FEATURE_INDEX
    )
    cat_split_counts["cqr_90_lo"] = count_categorical_eq_splits(
        cqr_90["model_low"].regressor_.booster_, AREA_CODE_FEATURE_INDEX
    )
    cat_split_counts["cqr_90_hi"] = count_categorical_eq_splits(
        cqr_90["model_high"].regressor_.booster_, AREA_CODE_FEATURE_INDEX
    )
    assert all(v > 0 for v in cat_split_counts.values()), f"Expected >0 categorical splits: {cat_split_counts}"

    # Verified training-only OOD bounds
    ood_bounds = compute_training_only_ood_bounds(train_rows, area_ids)

    # --- 4. Save Portable Local Gitignored Model Artifact & Verify Unpickling ---
    artifact = {
        "model_version": MODEL_VERSION,
        "experiment_label": (
            "exploratory area-scale retrospective rainfall error-estimation experiment (v2.1); "
            "offline research-only; not operational skill; not flood prediction; not P(BUST)"
        ),
        "research_only": True,
        "advisory_output": False,
        "operational_output": False,
        "forecast_source_scope": "GEFSv12 retrospective c00 00Z (+3h to +27h) verified vs IMD RF25 03Z",
        "dataset_sha256": v2_sha256,
        "manifest_sha256": manifest_sha256,
        "trained_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "feature_names": MODEL_V2_1_FEATURE_NAMES,
        "required_input_fields": list(REQUIRED_FORECAST_INPUT_FIELDS),
        "area_ids": area_ids,
        "area_to_code": area_to_code,
        "area_metadata": area_metadata,
        "neighbor_graph": neighbor_graph,
        "point_estimators": point_estimators,
        "cqr": {
            "80": cqr_80,
            "90": cqr_90,
            "calibration_split": "validation_2017_only",
            "note": (
                "Conformalized Quantile Regression (CQR) marginal coverage intervals for continuous abs_error_mm; "
                "NOT binary P(BUST) probability calibration."
            ),
        },
        "training_only_ood_bounds": ood_bounds,
        "seeds": SEEDS,
        "hgb_seed": HGB_SEED,
    }

    MODEL_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MODEL_OUT_PATH.open("wb") as f:
        pickle.dump(artifact, f)
    model_sha256 = sha256_file(MODEL_OUT_PATH)

    # Round-trip unpickle verification
    with MODEL_OUT_PATH.open("rb") as f:
        reloaded = pickle.load(f)
    pred_te_check = predict_v2_1_point_ensemble(reloaded["point_estimators"], X_te[:50])
    assert np.allclose(pred_te[:50], pred_te_check, atol=1e-12)

    # --- 5. Assemble Comprehensive Local Report ---
    test_by_year: dict[str, Any] = {}
    for yr in (2018, 2019):
        mk = yr_te == yr
        test_by_year[str(yr)] = {
            "n_rows": int(mk.sum()),
            "unique_dates": len({r["valid_date_imd"] for r in test_rows if int(r["valid_year"]) == yr}),
            "raw_gefs_c00_rainfall_forecast_mae_mm": round(float(np.mean(y_te[mk])), 4),
            "error_estimation_mae_mm": {
                "baseline_global_median": round(float(mean_absolute_error(y_te[mk], b_global_te[mk])), 4),
                "baseline_month_median": round(float(mean_absolute_error(y_te[mk], b_month_te[mk])), 4),
                "baseline_area_median": round(float(mean_absolute_error(y_te[mk], b_area_te[mk])), 4),
                "baseline_area_month_median": round(float(mean_absolute_error(y_te[mk], b_am_te[mk])), 4),
                "baseline_forecast_amount_decile_median": round(float(mean_absolute_error(y_te[mk], b_fbin_te[mk])), 4),
                "baseline_forecast_amount_l1_linear": round(float(mean_absolute_error(y_te[mk], b_flin_te[mk])), 4),
                "baseline_per_area_forecast_l1_linear": round(float(mean_absolute_error(y_te[mk], b_palin_te[mk])), 4),
                "v2_base19_lgbm_l1": round(float(mean_absolute_error(y_te[mk], p_v2_ref_te[mk])), 4),
                "v2_1_39f_blend_lgbm_hgb": round(float(mean_absolute_error(y_te[mk], pred_te[mk])), 4),
            },
            "cqr_80_test": evaluate_cqr(y_te[mk], lo80_te[mk], hi80_te[mk], f_te[mk]),
            "cqr_90_test": evaluate_cqr(y_te[mk], lo90_te[mk], hi90_te[mk], f_te[mk]),
        }

    a_te_arr = np.asarray(a_te)
    test_by_area: dict[str, Any] = {}
    wins_vs_palin = 0
    wins_vs_v2 = 0
    for aid in area_ids:
        mk = a_te_arr == aid
        m_pa = float(mean_absolute_error(y_te[mk], b_palin_te[mk]))
        m_v2 = float(mean_absolute_error(y_te[mk], p_v2_ref_te[mk]))
        m_v21 = float(mean_absolute_error(y_te[mk], pred_te[mk]))
        if m_v21 < m_pa:
            wins_vs_palin += 1
        if m_v21 < m_v2:
            wins_vs_v2 += 1
        test_by_area[aid] = {
            "area_label": area_metadata[aid]["area_label"],
            "imd_valid_fraction": area_metadata[aid]["imd_valid_fraction"],
            "n_test_rows": int(mk.sum()),
            "raw_gefs_c00_rainfall_forecast_mae_mm": round(float(np.mean(y_te[mk])), 4),
            "mae_per_area_l1_linear_mm": round(m_pa, 4),
            "mae_v2_base19_lgbm_mm": round(m_v2, 4),
            "mae_v2_1_blend_mm": round(m_v21, 4),
            "rmse_v2_1_blend_mm": round(float(root_mean_squared_error(y_te[mk], pred_te[mk])), 4),
            "cqr_80_coverage": round(float(np.mean((y_te[mk] >= lo80_te[mk]) & (y_te[mk] <= hi80_te[mk]))), 4),
            "cqr_90_coverage": round(float(np.mean((y_te[mk] >= lo90_te[mk]) & (y_te[mk] <= hi90_te[mk]))), 4),
        }

    # Mean feature gain across the 5 LightGBM point seeds
    gains_mat = np.asarray(
        [w.regressor_.booster_.feature_importance(importance_type="gain") for w in point_estimators["lgbm_seeds"]],
        dtype=np.float64,
    )
    splits_mat = np.asarray(
        [w.regressor_.booster_.feature_importance(importance_type="split") for w in point_estimators["lgbm_seeds"]],
        dtype=np.float64,
    )
    feature_importances = {
        name: {
            "mean_split_count": round(float(ms), 2),
            "mean_gain": round(float(mg), 4),
        }
        for name, ms, mg in sorted(
            zip(MODEL_V2_1_FEATURE_NAMES, splits_mat.mean(axis=0), gains_mat.mean(axis=0)),
            key=lambda item: item[2],
            reverse=True,
        )
    }

    report = {
        "report_version": "2.1",
        "model_version": MODEL_VERSION,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "storage_notice": "LOCAL-ONLY GITIGNORED REPORT under data/processed/ (do NOT commit to public GitHub).",
        "experiment_label": artifact["experiment_label"],
        "honesty_and_holdout_disclosure": {
            "model_and_feature_selection_split": "Strictly 4-year expanding-window CV on 2014, 2015, 2016, 2017 (2018-2019 never used for selection, tuning, or CQR calibration).",
            "test_2018_2019_status": (
                "POST-V2 COMPARISON: 2018-2019 was previously examined when evaluating v2. "
                "Therefore 2018-2019 metrics below are a transparent post-v2 comparison, NOT a fresh unseen holdout. "
                "Primary unbiased selection evidence is the 4-year expanding-window CV (2014-2017)."
            ),
            "cqr_vs_probability_calibration_distinction": (
                "CQR provides distribution-free marginal prediction intervals for continuous abs_error_mm (mm). "
                "It is NOT binary probability calibration for P(BUST), and no bust threshold is defined."
            ),
            "exchangeability_caveat": (
                "Standard split CQR assumes exchangeable calibration/test pairs; daily multi-basin weather has "
                "temporal and spatial correlation, so empirical coverage is verified per year (2016, 2017, 2018, 2019) "
                "and across forecast-intensity regimes."
            ),
        },
        "dataset": {
            "path": str(V2_CSV_PATH.relative_to(ROOT)).replace("\\", "/"),
            "sha256": v2_sha256,
            "manifest_sha256": manifest_sha256,
            "splits": {
                "train_2010_2016": {"rows": len(train_rows), "unique_dates": len(train_dates), "years": 7},
                "validation_calibration_2017": {"rows": len(val_rows), "unique_dates": len(val_dates), "years": 1},
                "test_2018_2019": {"rows": len(test_rows), "unique_dates": len(test_dates), "years": 2},
            },
        },
        "environment": {
            "python": platform.python_version(),
            "lightgbm": lgb.__version__,
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "seeds": SEEDS,
        },
        "features": {
            "count": len(MODEL_V2_1_FEATURE_NAMES),
            "names": MODEL_V2_1_FEATURE_NAMES,
            "categorical": ["area_code"],
            "verified_categorical_eq_split_counts": cat_split_counts,
            "excluded_forbidden_verified": sorted(FORBIDDEN_POST_T0_FIELDS),
        },
        "training_only_ood_bounds": ood_bounds,
        "expanding_window_cv_2014_2017_dev_only": expanding_cv,
        "dev_cqr_out_of_time_checks": dev_cqr_checks,
        "raw_rainfall_forecast_mae_separate": {
            "note": "Raw GEFSv12 c00 area-mean rainfall forecast MAE = mean(|forecast_mm - observed_mm|). Distinct from error-estimation MAE.",
            "train_2010_2016_mm": round(float(np.mean(y_tr)), 4),
            "validation_2017_mm": round(float(np.mean(y_va)), 4),
            "test_2018_2019_pooled_mm": round(float(np.mean(y_te)), 4),
            "test_2018_mm": round(float(np.mean(y_te[yr_te == 2018])), 4),
            "test_2019_mm": round(float(np.mean(y_te[yr_te == 2019])), 4),
        },
        "metrics_validation_2017_error_estimation": {
            "n_rows": len(val_rows),
            "unique_dates": len(val_dates),
            "baseline_global_median": eval_error_metrics(y_va, b_global_va),
            "baseline_month_median": eval_error_metrics(y_va, b_month_va),
            "baseline_area_median": eval_error_metrics(y_va, b_area_va),
            "baseline_area_month_median": eval_error_metrics(y_va, b_am_va),
            "baseline_forecast_amount_decile_median": eval_error_metrics(y_va, b_fbin_va),
            "baseline_forecast_amount_l1_linear": eval_error_metrics(y_va, b_flin_va),
            "baseline_per_area_forecast_l1_linear": eval_error_metrics(y_va, b_palin_va),
            "v2_base19_lgbm_l1": eval_error_metrics(y_va, p_v2_ref_va),
            "v2_1_39f_blend_lgbm_hgb": eval_error_metrics(y_va, pred_va),
        },
        "metrics_test_2018_2019_post_v2_comparison": {
            "n_rows": len(test_rows),
            "unique_dates": len(test_dates),
            "test_years": 2,
            "baseline_global_median": eval_error_metrics(y_te, b_global_te),
            "baseline_month_median": eval_error_metrics(y_te, b_month_te),
            "baseline_area_median": eval_error_metrics(y_te, b_area_te),
            "baseline_area_month_median": eval_error_metrics(y_te, b_am_te),
            "baseline_forecast_amount_decile_median": eval_error_metrics(y_te, b_fbin_te),
            "baseline_forecast_amount_l1_linear": eval_error_metrics(y_te, b_flin_te),
            "baseline_per_area_forecast_l1_linear": eval_error_metrics(y_te, b_palin_te),
            "v2_base19_lgbm_l1": eval_error_metrics(y_te, p_v2_ref_te),
            "v2_1_39f_blend_lgbm_hgb": eval_error_metrics(y_te, pred_te),
            "area_win_counts_out_of_25": {
                "v2_1_beats_per_area_l1_linear": wins_vs_palin,
                "v2_1_beats_v2_base19_lgbm": wins_vs_v2,
            },
        },
        "cqr_calibration_2017_and_test_2018_2019": {
            "cqr_80": {
                "nominal_coverage": 0.80,
                "q_corr_mm_from_2017_cal": round(cqr_80["q_corr_mm"], 4),
                "raw_2017_cal_coverage": cqr_80["raw_cal_coverage"],
                "test_2018_2019_pooled": evaluate_cqr(y_te, lo80_te, hi80_te, f_te),
            },
            "cqr_90": {
                "nominal_coverage": 0.90,
                "q_corr_mm_from_2017_cal": round(cqr_90["q_corr_mm"], 4),
                "raw_2017_cal_coverage": cqr_90["raw_cal_coverage"],
                "test_2018_2019_pooled": evaluate_cqr(y_te, lo90_te, hi90_te, f_te),
            },
        },
        "exploratory_date_block_uncertainty_test": {
            "v2_1_minus_area_month_median": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, b_am_te),
            "v2_1_minus_global_fcst_l1_linear": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, b_flin_te),
            "v2_1_minus_per_area_fcst_l1_linear": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, b_palin_te),
            "v2_1_minus_v2_base19_lgbm": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, p_v2_ref_te),
        },
        "test_by_year": test_by_year,
        "test_by_area": test_by_area,
        "metrics_train_diagnostic_only": eval_error_metrics(y_tr, pred_tr),
        "feature_importances_mean_5seeds": feature_importances,
        "local_gitignored_artifacts": {
            "script": "scripts/train_exploratory_area_v2_1.py",
            "model": "model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl",
            "model_sha256": model_sha256,
            "report": "data/processed/EXPLORATORY_MODEL_V2_1_REPORT.json",
        },
    }

    REPORT_OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved v2.1 model -> {MODEL_OUT_PATH} (sha256={model_sha256[:12]}...) and report -> {REPORT_OUT_PATH}")
    return report


def main() -> int:
    run_v2_1_experiment()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
