"""Unit tests for Phase 5.8 calibration review, reliability diagrams & CSV/JSON exports."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from backend.model_training.calibration import CalibratorFitter
from backend.model_training.calibration_review import generate_calibration_review
from backend.model_training.lightgbm_trainer import LightGBMTrainer
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)


def test_calibration_review_exports_valid_png_csv_and_json(tmp_path: Path) -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())
    lgbm_art = LightGBMTrainer().train(split)
    cal_art = CalibratorFitter.fit_on_validation(
        method="platt",
        val_records=split.val_records,
        split_manifest=split.manifest,
        base_model_artifact=lgbm_art,
        min_val_samples=15,
    )

    raw_test = LightGBMTrainer.predict_proba(lgbm_art, split.test_records)
    cal_test = CalibratorFitter.transform(cal_art, raw_test)

    review = generate_calibration_review(
        records=split.test_records,
        uncalibrated_probs=raw_test,
        calibrated_probs=cal_test,
        is_synthetic_non_production=True,
        n_bins=10,
        sparse_bin_threshold=5,
        output_dir=tmp_path,
    )

    csv_file = tmp_path / "calibration_bins.csv"
    json_file = tmp_path / "calibration_metrics.json"
    png_file = tmp_path / "reliability_diagram.png"

    assert csv_file.exists() and json_file.exists() and png_file.exists()
    assert png_file.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    with csv_file.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 20  # 10 uncalibrated + 10 calibrated bins
    assert {r["curve_type"] for r in rows} == {"uncalibrated", "calibrated"}

    metrics_doc = json.loads(json_file.read_text(encoding="utf-8"))
    assert metrics_doc["is_synthetic_non_production"] is True
    assert metrics_doc["uncalibrated"]["ece"] == review.uncalibrated_ece
    assert metrics_doc["calibrated"]["ece"] == review.calibrated_ece
