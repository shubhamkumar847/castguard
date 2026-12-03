"""Local-only exploratory regression experiment on area-based dataset v2 (25 sub-basins).

EXPERIMENT LABEL:
  exploratory area-scale retrospective error-estimation experiment; not operational skill;
  not flood prediction; not P(BUST); not authorized for live ingestion or UI integration.

Tracked script / local gitignored outputs:
  - Script: scripts/train_exploratory_area_v2.py (tracked code only)
  - Model:  model_artifacts/exploratory_lgbm_area_abs_error_v2.pkl (local, gitignored)
  - Report: data/processed/EXPLORATORY_MODEL_V2_REPORT.json (local, gitignored)

Target:
  abs_error_mm = abs(forecast_mm - observed_mm)
  where forecast_mm and observed_mm are cosine-latitude-weighted means over common,
  IMD-valid 0.25-deg grid cells whose centres fall inside each HydroBASINS polygon.
"""

from __future__ import annotations

import csv
import datetime as dt
import functools
import hashlib
import json
import math
import pickle
import platform
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import scipy
import scipy.optimize
import sklearn
from sklearn.compose import TransformedTargetRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT = Path(__file__).resolve().parents[1]
V2_CSV_PATH = ROOT / "data/processed/area_dataset_v2_2010_2019_25subbasins.csv"
V2_MANIFEST_PATH = ROOT / "data/processed/area_manifest_v2_25subbasins.json"
MODEL_OUT_PATH = ROOT / "model_artifacts/exploratory_lgbm_area_abs_error_v2.pkl"
REPORT_OUT_PATH = ROOT / "data/processed/EXPLORATORY_MODEL_V2_REPORT.json"

SEED = 42
BLOCK_DAYS = 7
N_BOOT = 2000

# Strict allowlist of forecast-time (t0) and static pre-issue area features
ALLOWED_CSV_PREDICTOR_COLUMNS = [
    "forecast_mm",
    "fcst_0_3h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "fcst_cell_max_mm",
    "fcst_cell_std_mm",
    "valid_month",
    "valid_day_of_year",
    "area_id",
    "polygon_area_km2",
    "imd_valid_cells",
    "imd_valid_fraction",
    "centroid_lat",
    "centroid_lon",
    "hydrobasins_level",
]

FORBIDDEN_PREDICTOR_COLUMNS = {
    "observed_mm",
    "obs_cell_max_mm",
    "signed_error_mm",
    "abs_error_mm",
    "bust_label",
    "bust_threshold",
    "p_bust",
    "flood_probability",
    "warning",
}

MODEL_FEATURE_NAMES = [
    "forecast_mm",
    "fcst_0_3h_mm",
    "fcst_3_6h_mm",
    "fcst_6_12h_mm",
    "fcst_12_18h_mm",
    "fcst_18_24h_mm",
    "fcst_24_27h_mm",
    "fcst_cell_max_mm",
    "fcst_cell_std_mm",
    "valid_month",
    "doy_sin",
    "doy_cos",
    "area_code",
    "polygon_area_km2",
    "imd_valid_cells",
    "imd_valid_fraction",
    "centroid_lat",
    "centroid_lon",
    "hydrobasins_level",
]


def make_nonnegative_lgbm(est: lgb.LGBMRegressor) -> TransformedTargetRegressor:
    """Wrap LGBMRegressor in a portable sklearn TransformedTargetRegressor clipping predictions >= 0.0."""
    return TransformedTargetRegressor(
        regressor=est,
        func=np.asarray,
        inverse_func=functools.partial(np.clip, a_min=0.0, a_max=None),
        check_inverse=False,
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_features(rows: list[dict[str, str]], area_to_code: dict[str, int]) -> np.ndarray:
    overlap = FORBIDDEN_PREDICTOR_COLUMNS.intersection(ALLOWED_CSV_PREDICTOR_COLUMNS)
    if overlap:
        raise AssertionError(f"Causality violation: {overlap}")

    feats = []
    for r in rows:
        doy = float(r["valid_day_of_year"])
        ang = 2.0 * math.pi * doy / 365.25
        feats.append(
            [
                float(r["forecast_mm"]),
                float(r["fcst_0_3h_mm"]),
                float(r["fcst_3_6h_mm"]),
                float(r["fcst_6_12h_mm"]),
                float(r["fcst_12_18h_mm"]),
                float(r["fcst_18_24h_mm"]),
                float(r["fcst_24_27h_mm"]),
                float(r["fcst_cell_max_mm"]),
                float(r["fcst_cell_std_mm"]),
                float(r["valid_month"]),
                math.sin(ang),
                math.cos(ang),
                float(area_to_code[r["area_id"]]),
                float(r["polygon_area_km2"]),
                float(r["imd_valid_cells"]),
                float(r["imd_valid_fraction"]),
                float(r["centroid_lat"]),
                float(r["centroid_lon"]),
                float(r["hydrobasins_level"]),
            ]
        )
    return np.asarray(feats, dtype=np.float64)


def fit_l1_linear_1d(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Fit y ~ clip(a + b * x, 0, inf) minimizing L1 loss (MAE) strictly on training data."""
    # Initialize at OLS/median slope, refine with Nelder-Mead on exact L1 objective
    slope_init = float(np.cov(x, y)[0, 1] / max(np.var(x), 1e-12))
    intercept_init = float(np.median(y - slope_init * x))

    def loss(theta: np.ndarray) -> float:
        pred = np.clip(theta[0] + theta[1] * x, 0.0, None)
        return float(np.mean(np.abs(y - pred)))

    res = scipy.optimize.minimize(
        loss,
        x0=np.array([intercept_init, slope_init], dtype=np.float64),
        method="Nelder-Mead",
        options={"xatol": 1e-7, "fatol": 1e-7, "maxiter": 2000},
    )
    return float(res.x[0]), float(res.x[1])


def fit_forecast_binned_median(x_train: np.ndarray, y_train: np.ndarray, n_bins: int = 10) -> tuple[np.ndarray, np.ndarray]:
    """Fit nonparametric decile-binned median of abs_error_mm conditioned solely on forecast_mm (train only)."""
    qs = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(x_train, qs))
    if len(edges) < 3:
        return np.array([-np.inf, np.inf]), np.array([float(np.median(y_train))])
    inner_edges = edges[1:-1]
    bin_ids = np.digitize(x_train, inner_edges, right=False)
    meds = np.array(
        [float(np.median(y_train[bin_ids == b])) if np.any(bin_ids == b) else float(np.median(y_train)) for b in range(len(inner_edges) + 1)],
        dtype=np.float64,
    )
    return inner_edges, meds


def predict_forecast_binned_median(x: np.ndarray, inner_edges: np.ndarray, meds: np.ndarray) -> np.ndarray:
    bin_ids = np.digitize(x, inner_edges, right=False)
    return np.clip(meds[bin_ids], 0.0, None)


def eval_error_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    y_pred = np.asarray(y_pred, dtype=np.float64)
    return {
        "n_rows": int(len(y_true)),
        "mae_mm": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "rmse_mm": round(float(root_mean_squared_error(y_true, y_pred)), 4),
        "median_abs_residual_mm": round(float(np.median(np.abs(y_true - y_pred))), 4),
        "min_pred_mm": round(float(y_pred.min()), 6),
    }


def date_block_bootstrap_diff_ci(
    rows: list[dict[str, str]],
    y_true: np.ndarray,
    pred_model: np.ndarray,
    pred_base: np.ndarray,
    block_days: int = BLOCK_DAYS,
    n_boot: int = N_BOOT,
    seed: int = SEED,
) -> dict[str, Any]:
    """Exploratory contiguous date-block bootstrap keeping all 25 areas together per date.

    Resamples contiguous 7-day blocks strictly within each monsoon year (never crossing
    Sept 30 -> June 1 year boundaries). Negative mean_diff favors the model.
    NOT a formal significance test: only 2 test years (2018, 2019) limit inference.
    """
    # Group row-level loss difference by (year, valid_date_imd) across all 25 areas together
    loss_diff = np.abs(y_true - pred_model) - np.abs(y_true - pred_base)
    by_year_date: dict[int, dict[str, list[float]]] = {}
    for r, d in zip(rows, loss_diff):
        yr = int(r["valid_year"])
        vd = r["valid_date_imd"]
        by_year_date.setdefault(yr, {}).setdefault(vd, []).append(float(d))

    # Build ordered daily-mean loss-diff series per year
    year_series: list[np.ndarray] = []
    for yr in sorted(by_year_date.keys()):
        dates = sorted(by_year_date[yr].keys())
        daily_means = np.array([float(np.mean(by_year_date[yr][vd])) for vd in dates], dtype=np.float64)
        year_series.append(daily_means)

    rng = np.random.default_rng(seed)
    boot_means = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        sampled_days: list[np.ndarray] = []
        for series in year_series:
            n_d = len(series)
            n_blocks = int(math.ceil(n_d / block_days))
            max_start = max(1, n_d - block_days + 1)
            starts = rng.integers(0, max_start, size=n_blocks)
            blocks = np.concatenate([series[s : s + block_days] for s in starts])[:n_d]
            sampled_days.append(blocks)
        boot_means[b] = float(np.mean(np.concatenate(sampled_days)))

    return {
        "method": f"exploratory_contiguous_{block_days}day_block_bootstrap_within_year_all_areas_grouped",
        "n_replicates": n_boot,
        "test_years_count": len(year_series),
        "caveat": "Exploratory uncertainty range only; NOT a formal significance claim because only 2 test years (2018-2019) are observed.",
        "observed_diff_mae_mm": round(float(np.mean(loss_diff)), 4),
        "p025_mm": round(float(np.percentile(boot_means, 2.5)), 4),
        "p975_mm": round(float(np.percentile(boot_means, 97.5)), 4),
    }


def run_v2_experiment() -> dict[str, Any]:
    if not V2_CSV_PATH.exists():
        raise FileNotFoundError(f"v2 CSV missing: {V2_CSV_PATH}")

    v2_sha256 = sha256_file(V2_CSV_PATH)
    manifest = json.loads(V2_MANIFEST_PATH.read_text(encoding="utf-8"))

    with V2_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("included_in_modeling") == "true"]

    # Verify target arithmetic and date-grouped chronological splits
    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "validation"]
    test_rows = [r for r in rows if r["split"] == "test"]

    train_dates = {r["valid_date_imd"] for r in train_rows}
    val_dates = {r["valid_date_imd"] for r in val_rows}
    test_dates = {r["valid_date_imd"] for r in test_rows}
    assert not (train_dates & val_dates) and not (train_dates & test_dates) and not (val_dates & test_dates)
    assert max(int(r["valid_year"]) for r in train_rows) == 2016
    assert {int(r["valid_year"]) for r in val_rows} == {2017}
    assert {int(r["valid_year"]) for r in test_rows} == {2018, 2019}

    # Deterministic area_id -> integer code mapping from manifest order
    area_ids = [a["area_id"] for a in manifest["areas"]]
    area_to_code = {aid: i for i, aid in enumerate(area_ids)}

    X_tr = build_features(train_rows, area_to_code)
    y_tr = np.asarray([float(r["abs_error_mm"]) for r in train_rows], dtype=np.float64)
    f_tr = X_tr[:, 0]  # forecast_mm
    m_tr = np.asarray([int(r["valid_month"]) for r in train_rows], dtype=int)
    a_tr = [r["area_id"] for r in train_rows]

    X_va = build_features(val_rows, area_to_code)
    y_va = np.asarray([float(r["abs_error_mm"]) for r in val_rows], dtype=np.float64)
    f_va = X_va[:, 0]
    m_va = np.asarray([int(r["valid_month"]) for r in val_rows], dtype=int)
    a_va = [r["area_id"] for r in val_rows]

    X_te = build_features(test_rows, area_to_code)
    y_te = np.asarray([float(r["abs_error_mm"]) for r in test_rows], dtype=np.float64)
    f_te = X_te[:, 0]
    m_te = np.asarray([int(r["valid_month"]) for r in test_rows], dtype=int)
    a_te = [r["area_id"] for r in test_rows]
    yr_te = np.asarray([int(r["valid_year"]) for r in test_rows], dtype=int)

    # --- Training-only Baselines ---
    # 1. Global median
    g_med = float(np.median(y_tr))
    b_global_va = np.full_like(y_va, g_med)
    b_global_te = np.full_like(y_te, g_med)

    # 2. Month-specific median
    month_meds = {mo: float(np.median(y_tr[m_tr == mo])) for mo in (6, 7, 8, 9)}
    b_month_va = np.asarray([month_meds[m] for m in m_va], dtype=np.float64)
    b_month_te = np.asarray([month_meds[m] for m in m_te], dtype=np.float64)

    # 3. Area-specific median
    a_tr_arr = np.asarray(a_tr)
    area_meds = {aid: float(np.median(y_tr[a_tr_arr == aid])) for aid in area_ids}
    b_area_va = np.asarray([area_meds[aid] for aid in a_va], dtype=np.float64)
    b_area_te = np.asarray([area_meds[aid] for aid in a_te], dtype=np.float64)

    # 4. Area-month median
    area_month_meds: dict[tuple[str, int], float] = {}
    for aid in area_ids:
        for mo in (6, 7, 8, 9):
            mask = (a_tr_arr == aid) & (m_tr == mo)
            area_month_meds[(aid, mo)] = float(np.median(y_tr[mask])) if mask.any() else area_meds[aid]
    b_am_va = np.asarray([area_month_meds[(aid, m)] for aid, m in zip(a_va, m_va)], dtype=np.float64)
    b_am_te = np.asarray([area_month_meds[(aid, m)] for aid, m in zip(a_te, m_te)], dtype=np.float64)

    # 5a. Simple forecast-amount-conditioned L1 linear baseline (2 params: intercept + slope on forecast_mm)
    fcst_a, fcst_b = fit_l1_linear_1d(f_tr, y_tr)
    b_flin_va = np.clip(fcst_a + fcst_b * f_va, 0.0, None)
    b_flin_te = np.clip(fcst_a + fcst_b * f_te, 0.0, None)

    # 5b. Nonparametric 10-decile forecast-amount-conditioned median baseline (train only)
    f_edges, f_bin_meds = fit_forecast_binned_median(f_tr, y_tr, n_bins=10)
    b_fbin_va = predict_forecast_binned_median(f_va, f_edges, f_bin_meds)
    b_fbin_te = predict_forecast_binned_median(f_te, f_edges, f_bin_meds)

    # --- Pooled LightGBM L1 Regressor (validation-only model selection) ---
    cat_idx = [MODEL_FEATURE_NAMES.index("area_code")]
    base_params = {
        "objective": "regression_l1",
        "learning_rate": 0.05,
        "min_child_samples": 40,
        "subsample": 0.8,
        "subsample_freq": 1,
        "colsample_bytree": 0.8,
        "reg_alpha": 1.0,
        "reg_lambda": 2.0,
        "random_state": SEED,
        "n_jobs": 1,
        "verbose": -1,
    }

    sweep: list[dict[str, Any]] = []
    best_wrapper: TransformedTargetRegressor | None = None
    best_val_mae = float("inf")
    best_cfg: dict[str, Any] = {}

    for num_leaves, max_depth in ((15, 4), (31, 6)):
        for n_est in (100, 200, 300, 400):
            est = lgb.LGBMRegressor(
                n_estimators=n_est,
                num_leaves=num_leaves,
                max_depth=max_depth,
                **base_params,
            )
            wrapper = make_nonnegative_lgbm(est)
            wrapper.fit(X_tr, y_tr, categorical_feature=cat_idx)
            p_va = wrapper.predict(X_va)
            v_mae = float(mean_absolute_error(y_va, p_va))
            sweep.append(
                {
                    "num_leaves": num_leaves,
                    "max_depth": max_depth,
                    "n_estimators": n_est,
                    "val_mae_mm": round(v_mae, 4),
                }
            )
            if v_mae < best_val_mae:
                best_val_mae = v_mae
                best_wrapper = wrapper
                best_cfg = {"num_leaves": num_leaves, "max_depth": max_depth, "n_estimators": n_est}

    assert best_wrapper is not None

    # Evaluate selected model ONCE on untouched 2018-2019 test set
    pred_tr = best_wrapper.predict(X_tr)
    pred_va = best_wrapper.predict(X_va)
    pred_te = best_wrapper.predict(X_te)
    raw_unclipped_te_min = float(best_wrapper.regressor_.predict(X_te).min())
    assert float(pred_va.min()) >= 0.0 and float(pred_te.min()) >= 0.0

    # Save local gitignored model artifact (portable nonnegative wrapper!)
    MODEL_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MODEL_OUT_PATH.open("wb") as f:
        pickle.dump(
            {
                "experiment_label": "exploratory area-scale retrospective error-estimation experiment; not operational skill; not flood prediction",
                "dataset_sha256": v2_sha256,
                "model_wrapper": best_wrapper,
                "feature_names": MODEL_FEATURE_NAMES,
                "area_to_code": area_to_code,
                "selected_config": best_cfg,
                "seed": SEED,
            },
            f,
        )

    # Per-test-year breakdown (2018 vs 2019)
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
                "baseline_forecast_amount_l1_linear": round(float(mean_absolute_error(y_te[mk], b_flin_te[mk])), 4),
                "baseline_forecast_amount_decile_median": round(float(mean_absolute_error(y_te[mk], b_fbin_te[mk])), 4),
                "lgbm_l1_pooled": round(float(mean_absolute_error(y_te[mk], pred_te[mk])), 4),
            },
            "error_estimation_rmse_mm": {
                "baseline_area_month_median": round(float(root_mean_squared_error(y_te[mk], b_am_te[mk])), 4),
                "baseline_forecast_amount_l1_linear": round(float(root_mean_squared_error(y_te[mk], b_flin_te[mk])), 4),
                "lgbm_l1_pooled": round(float(root_mean_squared_error(y_te[mk], pred_te[mk])), 4),
            },
        }

    # Per-area test breakdown (25 areas, 244 test dates each)
    a_te_arr = np.asarray(a_te)
    test_by_area: dict[str, Any] = {}
    for a in manifest["areas"]:
        aid = a["area_id"]
        mk = a_te_arr == aid
        test_by_area[aid] = {
            "hybas_id": a["hybas_id"],
            "level": a["hydrobasins_level"],
            "region_group": a["region_group"],
            "area_label": a["area_label"],
            "imd_valid_fraction": a["imd_valid_fraction"],
            "n_test_rows": int(mk.sum()),
            "raw_gefs_c00_rainfall_forecast_mae_mm": round(float(np.mean(y_te[mk])), 4),
            "mae_area_median_mm": round(float(mean_absolute_error(y_te[mk], b_area_te[mk])), 4),
            "mae_area_month_median_mm": round(float(mean_absolute_error(y_te[mk], b_am_te[mk])), 4),
            "mae_fcst_l1_linear_mm": round(float(mean_absolute_error(y_te[mk], b_flin_te[mk])), 4),
            "mae_fcst_decile_median_mm": round(float(mean_absolute_error(y_te[mk], b_fbin_te[mk])), 4),
            "mae_lgbm_l1_mm": round(float(mean_absolute_error(y_te[mk], pred_te[mk])), 4),
            "rmse_lgbm_l1_mm": round(float(root_mean_squared_error(y_te[mk], pred_te[mk])), 4),
        }

    importances = {
        name: {
            "split_count": int(sc),
            "gain": round(float(gn), 4),
        }
        for name, sc, gn in zip(
            MODEL_FEATURE_NAMES,
            best_wrapper.regressor_.booster_.feature_importance(importance_type="split"),
            best_wrapper.regressor_.booster_.feature_importance(importance_type="gain"),
        )
    }

    report = {
        "report_version": "2.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "storage_notice": "LOCAL-ONLY GITIGNORED REPORT under data/processed/ (do NOT commit to public GitHub).",
        "experiment_label": "exploratory area-scale retrospective error-estimation experiment; not operational skill; not flood prediction; not P(BUST)",
        "authorization_and_governance_note": {
            "narrow_experiment_authorized_by_data_ml_owner": True,
            "scope_authorized": "Local-only exploratory regression estimating abs_error_mm in retrospective GEFSv12 c00 area-mean rainfall vs IMD rainfall.",
            "not_authorized": ["flood_prediction", "p_bust", "operational_use", "live_ingestion", "ui_integration", "public_repo_claims"],
            "brain_governance_conflict_status": (
                "UNRESOLVED_FOR_OFFICIAL_GATES: .brain/PROJECT.brain.json still records authorizations.model_training='NOT_AUTHORIZED' "
                "and 8 open Gate 0 decisions. .brain/ files were intentionally left unmodified per no-public-repo-edits constraint."
            ),
        },
        "target_and_spatial_caveat": {
            "target_definition": "abs_error_mm = abs(forecast_mm - observed_mm)",
            "aggregation_definition": "Cosine-latitude-weighted rainfall over common, IMD-valid 0.25-deg grid cells whose centres fall inside each HydroBASINS polygon.",
            "partial_basin_caveat": (
                "Sub-basins partially outside IMD's India-only mask (IMD-valid fraction < 1.0, >= 0.80) "
                "use the identical IMD-valid cell subset for both GEFS and IMD means; non-Indian areas are unverified."
            ),
            "known_areas_only_caveat": (
                "area_id (categorical area_code) is included as a predictor; test evaluation measures performance on these 25 KNOWN sub-basins and does NOT test generalization to unseen basins."
            ),
        },
        "dataset": {
            "path": str(V2_CSV_PATH.relative_to(ROOT)).replace("\\", "/"),
            "sha256": v2_sha256,
            "splits": {
                "train_2010_2016": {"rows": len(train_rows), "unique_dates": len(train_dates), "years": 7},
                "validation_2017": {"rows": len(val_rows), "unique_dates": len(val_dates), "years": 1},
                "test_2018_2019": {"rows": len(test_rows), "unique_dates": len(test_dates), "years": 2},
            },
        },
        "environment": {
            "python": platform.python_version(),
            "lightgbm": lgb.__version__,
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "seed": SEED,
        },
        "features": {
            "count": len(MODEL_FEATURE_NAMES),
            "names": MODEL_FEATURE_NAMES,
            "categorical": ["area_code"],
            "excluded_forbidden_verified": sorted(FORBIDDEN_PREDICTOR_COLUMNS),
        },
        "baselines_fitted_on_train_only": {
            "global_median_mm": round(g_med, 4),
            "month_medians_mm": {str(k): round(v, 4) for k, v in month_meds.items()},
            "forecast_amount_l1_linear_params": {"intercept": round(fcst_a, 6), "slope": round(fcst_b, 6)},
            "forecast_amount_decile_edges_mm": [round(float(x), 4) for x in f_edges],
            "forecast_amount_decile_medians_mm": [round(float(x), 4) for x in f_bin_meds],
        },
        "model_config": {
            "model_class": "sklearn.compose.TransformedTargetRegressor(lightgbm.LGBMRegressor, inverse_func=clip>=0)",
            "selected_by_validation_2017_mae": best_cfg,
            "base_params": base_params,
            "validation_sweep": sweep,
            "raw_unclipped_test_min_pred_mm": round(raw_unclipped_te_min, 6),
            "wrapped_test_min_pred_mm": round(float(pred_te.min()), 6),
        },
        "raw_rainfall_forecast_mae_separate": {
            "note": "Raw GEFSv12 c00 area-mean rainfall forecast MAE = mean(|forecast_mm - observed_mm|). Distinct from error-estimation MAE below.",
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
            "baseline_forecast_amount_l1_linear": eval_error_metrics(y_va, b_flin_va),
            "baseline_forecast_amount_decile_median": eval_error_metrics(y_va, b_fbin_va),
            "lgbm_l1_pooled": eval_error_metrics(y_va, pred_va),
        },
        "metrics_test_2018_2019_untouched_error_estimation": {
            "n_rows": len(test_rows),
            "unique_dates": len(test_dates),
            "test_years": 2,
            "baseline_global_median": eval_error_metrics(y_te, b_global_te),
            "baseline_month_median": eval_error_metrics(y_te, b_month_te),
            "baseline_area_median": eval_error_metrics(y_te, b_area_te),
            "baseline_area_month_median": eval_error_metrics(y_te, b_am_te),
            "baseline_forecast_amount_l1_linear": eval_error_metrics(y_te, b_flin_te),
            "baseline_forecast_amount_decile_median": eval_error_metrics(y_te, b_fbin_te),
            "lgbm_l1_pooled": eval_error_metrics(y_te, pred_te),
        },
        "exploratory_date_block_uncertainty_test": {
            "lgbm_minus_area_month_median": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, b_am_te),
            "lgbm_minus_forecast_amount_l1_linear": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, b_flin_te),
            "lgbm_minus_forecast_amount_decile_median": date_block_bootstrap_diff_ci(test_rows, y_te, pred_te, b_fbin_te),
        },
        "test_by_year": test_by_year,
        "test_by_area": test_by_area,
        "metrics_train_diagnostic_only": eval_error_metrics(y_tr, pred_tr),
        "feature_importances": importances,
        "local_gitignored_artifacts": {
            "script": "scripts/train_exploratory_area_v2.py",
            "model": "model_artifacts/exploratory_lgbm_area_abs_error_v2.pkl",
            "report": "data/processed/EXPLORATORY_MODEL_V2_REPORT.json",
        },
    }

    REPORT_OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved model -> {MODEL_OUT_PATH} and report -> {REPORT_OUT_PATH}")
    return report


def main() -> int:
    run_v2_experiment()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
