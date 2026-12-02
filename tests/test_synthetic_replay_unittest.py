import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))
from castguard.core import load_case, score_case

CASE = Path(__file__).parents[1] / ".brain/.testdata/v1/replay_case.json"


class SyntheticReplayTests(unittest.TestCase):
    def test_causality_and_demo(self):
        case = load_case(CASE)
        self.assertIsNone(case["verification"]["value"])
        self.assertEqual(score_case(case)["state"], "CAUTION")

    def test_abstain_withholds_probability(self):
        case = load_case(CASE)
        case["features"]["ood_score"] = 0.9
        result = score_case(case)
        self.assertEqual(result["state"], "ABSTAIN")
        self.assertIsNone(result["p_bust"])
        self.assertTrue(result["abstained"])

    def test_incomplete_input_abstains(self):
        case = load_case(CASE)
        case["features"]["source_complete"] = False
        self.assertEqual(score_case(case)["state"], "ABSTAIN")


if __name__ == "__main__":
    unittest.main()
