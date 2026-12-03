"""Data-independent unit tests for v2.1 shared features, CQR helpers, and P8 offline inference.

Does NOT read raw/processed IMD or GEFS files, local model pickles, or real weather data.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import lightgbm as lgb
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import area_v2_features as feat  # noqa: E402
import infer_exploratory_area_v2 as infer_v2  # noqa: E402
import train_exploratory_area_v2_1 as trainer_v21  # noqa: E402


def _make_synthetic_area_setup(n_areas: int = 25):
    area_ids = [f"hybas_syn_{i:02d}" for i in range(n_areas)]
    area_to_code = {aid: i for i, aid in enumerate(area_ids)}
    area_metadata = {}
    for i, aid in enumerate(area_ids):
        area_metadata[aid] = {
            "area_id": aid,
            "hybas_id": 4060000000 + i,
            "hydrobasins_level": 7 if i == 0 else 6,
            "region_group": "Syn",
            "area_label": f"Synthetic Basin {i:02d}",
            "polygon_area_km2": 10000.0 + i * 500.0,
            "imd_valid_cells": 16 + (i % 10),
            "imd_valid_fraction": 0.90,
            "centroid_lat": 23.0 + (i // 5) * 1.1,
            "centroid_lon": 85.0 + (i % 5) * 2.2,
        }
    neighbor_graph = feat.compute_neighbor_graph(area_metadata, k=4)
    return area_ids, area_to_code, area_metadata, neighbor_graph


def _make_valid_record(area_id: str, forecast_mm: float = 12.0, month: int = 7, doy: int = 191) -> dict:
    # Exact interval sum: 5 sub-intervals sum to forecast_mm
    f36 = round(forecast_mm * 0.10, 6)
    f612 = round(forecast_mm * 0.25, 6)
    f1218 = round(forecast_mm * 0.30, 6)
    f1824 = round(forecast_mm * 0.25, 6)
    f2427 = round(forecast_mm - (f36 + f612 + f1218 + f1824), 6)
    return {
        "area_id": area_id,
        "valid_month": month,
        "valid_day_of_year": doy,
        "forecast_mm": forecast_mm,
        "fcst_0_3h_mm": round(forecast_mm * 0.08, 6),
        "fcst_3_6h_mm": f36,
        "fcst_6_12h_mm": f612,
        "fcst_12_18h_mm": f1218,
        "fcst_18_24h_mm": f1824,
        "fcst_24_27h_mm": f2427,
        "fcst_cell_max_mm": round(forecast_mm * 1.4 + 0.5, 6),
        "fcst_cell_std_mm": round(forecast_mm * 0.25, 6),
    }


def _make_synthetic_estimator() -> tuple[infer_v2.AreaErrorEstimatorV21, dict[str, dict]]:
    area_ids, area_to_code, area_metadata, neighbor_graph = _make_synthetic_area_setup(25)
    rng = np.random.default_rng(123)

    # Generate 12 synthetic snapshots (300 rows) to fit lightweight fast models
    rows = []
    y_list = []
    for day in range(12):
        vd = f"2015-07-{day + 1:02d}"
        for idx, aid in enumerate(area_ids):
            fc = float(rng.uniform(0.0, 45.0))
            rec = _make_valid_record(aid, forecast_mm=fc, month=7, doy=182 + day)
            rec["valid_date_imd"] = vd
            rows.append(rec)
            y_list.append(max(0.0, 0.5 + 0.55 * fc + float(rng.normal(0.0, 2.5))))

    X = feat.build_v2_1_feature_matrix(rows, area_metadata, area_to_code, neighbor_graph)
    y = np.asarray(y_list, dtype=np.float64)

    lgb_wrap = feat.make_nonnegative_regressor(
        lgb.LGBMRegressor(
            objective="regression_l1", n_estimators=10, num_leaves=8, max_depth=3, random_state=0, verbose=-1
        )
    )
    lgb_wrap.fit(X, y, categorical_feature=[feat.AREA_CODE_FEATURE_INDEX])

    hgb_wrap = feat.make_nonnegative_regressor(
        HistGradientBoostingRegressor(
            loss="absolute_error",
            max_iter=10,
            max_leaf_nodes=8,
            max_depth=3,
            categorical_features=[feat.AREA_CODE_FEATURE_INDEX],
            random_state=0,
        )
    )
    hgb_wrap.fit(X, y)

    cqr_80 = trainer_v21.fit_and_calibrate_cqr(X[:200], y[:200], X[200:], y[200:], 0.20, 0.10, 0.90, seed=1)
    cqr_90 = trainer_v21.fit_and_calibrate_cqr(X[:200], y[:200], X[200:], y[200:], 0.10, 0.05, 0.95, seed=2)

    per_area_bounds = {
        aid: {
            "forecast_mm_train_max": 50.0,
            "forecast_mm_train_p999": 48.0,
            "fcst_cell_max_mm_train_max": 90.0,
        }
        for aid in area_ids
    }
    artifact = {
        "model_version": "synthetic_v2_1_unit_test",
        "dataset_sha256": "0" * 64,
        "manifest_sha256": "1" * 64,
        "area_ids": area_ids,
        "area_to_code": area_to_code,
        "area_metadata": area_metadata,
        "neighbor_graph": neighbor_graph,
        "point_estimators": {
            "lgbm_seeds": [lgb_wrap],
            "hgb": hgb_wrap,
            "weights": {"lgbm_mean": 0.5, "hgb": 0.5},
        },
        "cqr": {"80": cqr_80, "90": cqr_90},
        "training_only_ood_bounds": {
            "computed_on_split": "train_2010_2016_only",
            "global_forecast_mm_train_max": 100.0,
            "global_fcst_cell_max_mm_train_max": 200.0,
            "per_area_bounds": per_area_bounds,
        },
    }
    valid_snapshot = {aid: _make_valid_record(aid, forecast_mm=10.0 + (i % 5) * 3.0) for i, aid in enumerate(area_ids)}
    return infer_v2.AreaErrorEstimatorV21(artifact), valid_snapshot


class AreaV21AndP8InferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.estimator, cls.valid_snapshot = _make_synthetic_estimator()

    def test_feature_allowlist_has_zero_forbidden_overlap_and_exact_count(self):
        self.assertEqual(len(feat.MODEL_V2_1_FEATURE_NAMES), 39)
        self.assertEqual(feat.AREA_CODE_FEATURE_INDEX, 12)
        self.assertEqual(feat.FORBIDDEN_POST_T0_FIELDS.intersection(feat.MODEL_V2_1_FEATURE_NAMES), set())
        self.assertEqual(feat.FORBIDDEN_POST_T0_FIELDS.intersection(feat.REQUIRED_FORECAST_INPUT_FIELDS), set())

    def test_valid_snapshot_returns_nonnegative_ordered_cqr_and_null_prohibited_fields(self):
        res = self.estimator.score_snapshot(self.valid_snapshot)
        self.assertEqual(res["snapshot_status"], "OK")
        self.assertTrue(res["metadata"]["research_only"])
        self.assertFalse(res["metadata"]["advisory_output"])
        self.assertFalse(res["metadata"]["operational_output"])
        self.assertEqual(len(res["predictions"]), 25)

        for aid, pred in res["predictions"].items():
            self.assertEqual(pred["status"], "OK")
            pt = pred["estimated_abs_error_mm"]
            lo80, hi80 = pred["conformal_80_interval_mm"]
            lo90, hi90 = pred["conformal_90_interval_mm"]
            self.assertGreaterEqual(lo90, 0.0)
            self.assertLessEqual(lo90, lo80)
            self.assertLessEqual(lo80, pt)
            self.assertLessEqual(pt, hi80)
            self.assertLessEqual(hi80, hi90)
            # P7/P8 contract: prohibited outputs must always be None
            self.assertIsNone(pred["p_bust"])
            self.assertIsNone(pred["bust_label"])
            self.assertIsNone(pred["flood_probability"])
            self.assertIsNone(pred["warning"])

    def test_causality_guard_raises_on_any_post_t0_observation_or_error_key(self):
        for bad_key in ("observed_mm", "abs_error_mm", "signed_error_mm", "p_bust", "bust_label", "warning"):
            snap = {k: dict(v) for k, v in self.valid_snapshot.items()}
            snap["hybas_syn_00"][bad_key] = 5.0
            with self.assertRaises(feat.CausalityViolationError):
                self.estimator.score_snapshot(snap)

    def test_unsupported_source_and_window_abstain_cleanly(self):
        res_src = self.estimator.score_snapshot(self.valid_snapshot, forecast_source="GEFS_operational_live")
        self.assertEqual(res_src["snapshot_status"], "ABSTAIN")
        self.assertIn("UNSUPPORTED_FORECAST_SOURCE", res_src["snapshot_reason_codes"])
        self.assertIsNone(res_src["predictions"]["hybas_syn_00"]["estimated_abs_error_mm"])

        res_win = self.estimator.score_snapshot(self.valid_snapshot, valid_window_hours=(0, 24))
        self.assertEqual(res_win["snapshot_status"], "ABSTAIN")
        self.assertIn("UNSUPPORTED_VALID_WINDOW", res_win["snapshot_reason_codes"])

    def test_out_of_season_and_interval_sum_mismatch_abstain_cleanly(self):
        snap_month = {k: dict(v) for k, v in self.valid_snapshot.items()}
        snap_month["hybas_syn_00"]["valid_month"] = 1
        snap_month["hybas_syn_00"]["valid_day_of_year"] = 15
        res_m = self.estimator.score_snapshot(snap_month)
        self.assertEqual(res_m["snapshot_status"], "ABSTAIN")
        self.assertIn("OUT_OF_SEASON_MONTH", res_m["predictions"]["hybas_syn_00"]["reason_codes"])

        snap_sum = {k: dict(v) for k, v in self.valid_snapshot.items()}
        snap_sum["hybas_syn_00"]["fcst_3_6h_mm"] += 2.0  # breaks component sum
        res_s = self.estimator.score_snapshot(snap_sum)
        self.assertEqual(res_s["snapshot_status"], "ABSTAIN")
        self.assertIn("INTERVAL_SUM_MISMATCH", res_s["predictions"]["hybas_syn_00"]["reason_codes"])

    def test_incomplete_snapshot_or_unknown_area_abstains(self):
        snap_missing = {k: dict(v) for k, v in self.valid_snapshot.items() if k != "hybas_syn_24"}
        res = self.estimator.score_snapshot(snap_missing)
        self.assertEqual(res["snapshot_status"], "ABSTAIN")
        self.assertIn("INCOMPLETE_25_AREA_SNAPSHOT", res["snapshot_reason_codes"])
        self.assertIsNone(res["predictions"]["hybas_syn_24"]["estimated_abs_error_mm"])

    def test_training_only_ood_bound_triggers_structured_abstain(self):
        # Global training max in synthetic artifact is 100.0 mm; area max is 50.0 mm
        snap_global_ood = {k: dict(v) for k, v in self.valid_snapshot.items()}
        snap_global_ood["hybas_syn_00"] = _make_valid_record("hybas_syn_00", forecast_mm=120.0)
        res = self.estimator.score_snapshot(snap_global_ood)
        self.assertEqual(res["snapshot_status"], "PARTIAL_ABSTAIN")
        p0 = res["predictions"]["hybas_syn_00"]
        self.assertEqual(p0["status"], "ABSTAIN")
        self.assertIn("OOD_GLOBAL_TRAINING_BOUND_EXCEEDED", p0["reason_codes"])
        self.assertIsNone(p0["estimated_abs_error_mm"])
        self.assertIsNone(p0["conformal_80_interval_mm"])
        self.assertIsNone(p0["conformal_90_interval_mm"])
        # Other valid areas still return OK
        self.assertEqual(res["predictions"]["hybas_syn_01"]["status"], "OK")

        # Area training max exceeded (60.0 > 50.0) but within global max (100.0):
        snap_area_ood = {k: dict(v) for k, v in self.valid_snapshot.items()}
        snap_area_ood["hybas_syn_00"] = _make_valid_record("hybas_syn_00", forecast_mm=60.0)
        res_soft = self.estimator.score_snapshot(snap_area_ood, strict_per_area_ood=False)
        self.assertEqual(res_soft["predictions"]["hybas_syn_00"]["status"], "OK")
        self.assertIn("EXCEEDS_AREA_TRAIN_MAX", res_soft["predictions"]["hybas_syn_00"]["ood_flags"])

        res_strict = self.estimator.score_snapshot(snap_area_ood, strict_per_area_ood=True)
        self.assertEqual(res_strict["predictions"]["hybas_syn_00"]["status"], "ABSTAIN")
        self.assertIn("OOD_AREA_TRAINING_BOUND_EXCEEDED", res_strict["predictions"]["hybas_syn_00"]["reason_codes"])

    def test_per_area_l1_linear_baseline_fits_distinct_slopes(self):
        x = np.concatenate([np.linspace(0, 30, 40), np.linspace(0, 30, 40)])
        areas = ["A"] * 40 + ["B"] * 40
        y = np.concatenate([1.0 + 0.3 * np.linspace(0, 30, 40), 2.0 + 0.8 * np.linspace(0, 30, 40)])
        params = trainer_v21.fit_per_area_l1_linear(x, y, areas, ["A", "B"])
        self.assertAlmostEqual(params["A"][1], 0.3, places=2)
        self.assertAlmostEqual(params["B"][1], 0.8, places=2)
        preds = trainer_v21.predict_per_area_l1_linear(x, areas, params)
        self.assertGreaterEqual(float(preds.min()), 0.0)


if __name__ == "__main__":
    unittest.main()
