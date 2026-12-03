import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_point_dataset_v1 as builder
import train_exploratory_abs_error_v1 as trainer
import validate_point_dataset_v1 as validator

OPT_IN = os.environ.get("CASTGUARD_RUN_REAL_DATA_TESTS", "") == "1"
DATASET_PRESENT = validator.CLEAN_CSV_PATH.exists() and validator.ALL_CSV_PATH.exists()


class PointDatasetV1HelperTests(unittest.TestCase):
    def test_chronological_split_2010_2019(self):
        for yr in range(2010, 2017):
            self.assertEqual(builder.assign_split(yr, 2010, 2019), "train")
        self.assertEqual(builder.assign_split(2017, 2010, 2019), "validation")
        self.assertEqual(builder.assign_split(2018, 2010, 2019), "test")
        self.assertEqual(builder.assign_split(2019, 2010, 2019), "test")

    def test_chronological_split_2000_2019(self):
        self.assertEqual(builder.assign_split(2000, 2000, 2019), "train")
        self.assertEqual(builder.assign_split(2015, 2000, 2019), "train")
        self.assertEqual(builder.assign_split(2016, 2000, 2019), "validation")
        self.assertEqual(builder.assign_split(2017, 2000, 2019), "validation")
        self.assertEqual(builder.assign_split(2018, 2000, 2019), "test")
        self.assertEqual(builder.assign_split(2019, 2000, 2019), "test")

    def test_scheduled_valid_dates_jun_sep_count(self):
        dates = builder.scheduled_valid_dates(2010, 2019)
        self.assertEqual(len(dates), 10 * 122)
        self.assertEqual(dates[0].isoformat(), "2010-06-01")
        self.assertEqual(dates[-1].isoformat(), "2019-09-30")
        self.assertTrue(all(d.month in (6, 7, 8, 9) for d in dates))

    def test_parse_idx_and_ranges_merges_adjacent(self):
        sample_idx = "\n".join(
            [
                "1:0:d=2019071000:APCP:surface:0-3 hour acc fcst:ENS=low-res ctl",
                "2:100:d=2019071000:APCP:surface:0-6 hour acc fcst:ENS=low-res ctl",
                "3:250:d=2019071000:APCP:surface:6-9 hour acc fcst:ENS=low-res ctl",
                "4:400:d=2019071000:APCP:surface:6-12 hour acc fcst:ENS=low-res ctl",
                "5:550:d=2019071000:APCP:surface:12-15 hour acc fcst:ENS=low-res ctl",
                "6:700:d=2019071000:APCP:surface:12-18 hour acc fcst:ENS=low-res ctl",
                "7:850:d=2019071000:APCP:surface:18-21 hour acc fcst:ENS=low-res ctl",
                "8:1000:d=2019071000:APCP:surface:18-24 hour acc fcst:ENS=low-res ctl",
                "9:1150:d=2019071000:APCP:surface:24-27 hour acc fcst:ENS=low-res ctl",
                "10:1300:d=2019071000:APCP:surface:24-30 hour acc fcst:ENS=low-res ctl",
            ]
        )
        ranges, steps = builder.parse_idx_and_ranges(sample_idx)
        self.assertEqual(set(steps), builder.NEEDED_IDX_STEPS)
        self.assertEqual(ranges, [(0, 249), (400, 549), (700, 849), (1000, 1299)])

    def test_exploratory_trainer_enforces_causality(self):
        self.assertEqual(
            trainer.FORBIDDEN_FEATURE_COLUMNS.intersection(trainer.ALLOWED_RAW_FEATURE_COLUMNS),
            set(),
        )
        self.assertEqual(
            trainer.FORBIDDEN_FEATURE_COLUMNS.intersection(trainer.MODEL_FEATURE_NAMES),
            set(),
        )
        self.assertNotIn("observed_mm", trainer.MODEL_FEATURE_NAMES)
        self.assertNotIn("signed_error_mm", trainer.MODEL_FEATURE_NAMES)
        self.assertNotIn("abs_error_mm", trainer.MODEL_FEATURE_NAMES)

    @unittest.skipUnless(
        OPT_IN and DATASET_PRESENT,
        "Opt-in dataset v1 validation skipped (set CASTGUARD_RUN_REAL_DATA_TESTS=1 with built dataset in data/processed/).",
    )
    def test_built_point_dataset_v1_passes_qc(self):
        summary = validator.validate_dataset()
        self.assertEqual(summary["status"], "PASS", f"QC errors: {summary['errors']}")
        self.assertTrue(summary["smoke_case_verified"])
        self.assertGreaterEqual(summary["split_counts"]["train"], 200)
        self.assertGreaterEqual(summary["split_counts"]["validation"], 60)
        self.assertGreaterEqual(summary["split_counts"]["test"], 100)


if __name__ == "__main__":
    unittest.main()
