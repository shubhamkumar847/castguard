"""Data-independent unit tests for area-based dataset v2 helper logic and causality guards.

Does NOT read raw/processed IMD or GEFS files and does NOT train on real weather data.
"""

import pickle
import sys
import unittest
from pathlib import Path

import lightgbm as lgb
import numpy as np

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_area_dataset_v2 as builder_v2
import train_exploratory_area_v2 as trainer_v2
import validate_area_dataset_v2 as validator_v2


class AreaDatasetV2HelperTests(unittest.TestCase):
    def test_chronological_splits_match_v1_schedule(self):
        for yr in range(2010, 2017):
            self.assertEqual(builder_v2.assign_split(yr), "train")
        self.assertEqual(builder_v2.assign_split(2017), "validation")
        self.assertEqual(builder_v2.assign_split(2018), "test")
        self.assertEqual(builder_v2.assign_split(2019), "test")

    def test_only_teesta_l7_is_labelled_teesta_basin(self):
        teesta_ids = [
            hid for hid, (_grp, lbl) in builder_v2.AREA_LABELS.items() if "teesta" in lbl.lower()
        ]
        self.assertEqual(teesta_ids, [builder_v2.TEESTA_L7_HYBAS_ID])
        self.assertEqual(len(builder_v2.AREA_LABELS), 25)

    def test_trainer_enforces_strict_t0_causality_and_no_forbidden_columns(self):
        self.assertEqual(
            trainer_v2.FORBIDDEN_PREDICTOR_COLUMNS.intersection(
                trainer_v2.ALLOWED_CSV_PREDICTOR_COLUMNS
            ),
            set(),
        )
        self.assertEqual(
            trainer_v2.FORBIDDEN_PREDICTOR_COLUMNS.intersection(trainer_v2.MODEL_FEATURE_NAMES),
            set(),
        )
        for forbidden in ("observed_mm", "obs_cell_max_mm", "signed_error_mm", "abs_error_mm", "p_bust"):
            self.assertNotIn(forbidden, trainer_v2.MODEL_FEATURE_NAMES)
        self.assertTrue({"bust_label", "p_bust", "flood_probability", "warning"}.issubset(validator_v2.FORBIDDEN_COLUMNS))

    def test_l1_linear_and_decile_baselines_are_nonnegative_and_fit_synthetic_line(self):
        x = np.linspace(0.0, 40.0, 80)
        y = 1.0 + 0.5 * x
        a, b = trainer_v2.fit_l1_linear_1d(x, y)
        self.assertAlmostEqual(a, 1.0, places=2)
        self.assertAlmostEqual(b, 0.5, places=2)

        edges, meds = trainer_v2.fit_forecast_binned_median(x, y, n_bins=5)
        preds = trainer_v2.predict_forecast_binned_median(x, edges, meds)
        self.assertEqual(len(preds), len(x))
        self.assertGreaterEqual(float(preds.min()), 0.0)

    def test_nonnegative_lgbm_wrapper_is_picklable_and_clips_nonnegative(self):
        rng = np.random.default_rng(0)
        X = rng.normal(size=(60, 3))
        y = np.maximum(0.0, 2.0 * X[:, 0])
        est = lgb.LGBMRegressor(objective="regression_l1", n_estimators=5, max_depth=2, num_leaves=4, random_state=0, verbose=-1)
        wrapped = trainer_v2.make_nonnegative_lgbm(est)
        wrapped.fit(X, y)
        reloaded = pickle.loads(pickle.dumps(wrapped))
        preds = reloaded.predict(X)
        self.assertGreaterEqual(float(preds.min()), 0.0)


if __name__ == "__main__":
    unittest.main()
