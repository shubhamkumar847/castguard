import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_real_alignment_smoke as smoke


OPT_IN = os.environ.get("CASTGUARD_RUN_REAL_DATA_TESTS", "") == "1"
RAW_PRESENT = (
    smoke.IMD_PATH.exists()
    and smoke.GRIB_PATH.exists()
    and smoke.GRIB_PATH.stat().st_size == 28169736
)


class RealAlignmentSmokeTests(unittest.TestCase):
    @unittest.skipUnless(
        OPT_IN and RAW_PRESENT,
        "Opt-in raw-data smoke test skipped (set CASTGUARD_RUN_REAL_DATA_TESTS=1 with raw files in data/raw/).",
    )
    def test_point_scale_alignment_smoke_record(self):
        record = smoke.run_smoke_test()
        self.assertEqual(record["record_type"], "PROVISIONAL_REAL_RETROSPECTIVE_POINT_SCALE_ALIGNMENT_SMOKE_TEST")
        self.assertEqual(record["gate_status"], "PROVISIONAL_SMOKE_TEST_ONLY_NOT_PASSED")
        self.assertIsNone(record["bust_label"])
        self.assertIsNone(record["p_bust"])
        self.assertTrue(record["abstained"])
        self.assertTrue(record["advisory_only"])
        self.assertEqual(record["forecast_issue_time_utc"], "2019-07-10T00:00:00Z")
        self.assertEqual(record["valid_period_utc"]["start"], "2019-07-10T03:00:00Z")
        self.assertEqual(record["valid_period_utc"]["end"], "2019-07-11T03:00:00Z")
        self.assertEqual(record["spatial_definition"]["nearest_imd_grid_cell"], {"lat": 26.5, "lon": 88.75})
        self.assertEqual(record["spatial_definition"]["matched_gefsv12_grid_cell"], {"lat": 26.5, "lon": 88.75})
        self.assertEqual(record["units"], "mm")
        self.assertAlmostEqual(
            record["continuous_error"]["signed_error_forecast_minus_obs_mm"],
            round(record["forecast_value"] - record["observed_value"], 4),
            places=3,
        )
        self.assertAlmostEqual(
            record["continuous_error"]["abs_error_mm"],
            abs(record["continuous_error"]["signed_error_forecast_minus_obs_mm"]),
            places=3,
        )
        self.assertTrue(smoke.OUT_PATH.exists())
        saved = json.loads(smoke.OUT_PATH.read_text())
        self.assertIsNone(saved["p_bust"])
        self.assertIsNone(saved["bust_label"])


if __name__ == "__main__":
    unittest.main()
