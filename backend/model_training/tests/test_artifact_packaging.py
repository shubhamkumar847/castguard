"""Unit tests for Phase 5.9 reproducible experiment artifact packaging."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from backend.model_training.artifact_packager import package_experiment_bundle
from backend.model_training.baselines.historical import HistoricalBaselineEstimator
from backend.model_training.baselines.spread_only import SpreadOnlyBaselineEstimator
from backend.model_training.calibration import CalibratorFitter
from backend.model_training.calibration_review import generate_calibration_review
from backend.model_training.comparison import compare_models_on_identical_test_set
from backend.model_training.lightgbm_trainer import LightGBMTrainer
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)


def test_package_experiment_bundle_writes_checksummed_reproducible_files(tmp_path: Path) -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())

    hist = HistoricalBaselineEstimator.fit(split.train_records, split.manifest)
    spread = SpreadOnlyBaselineEstimator().fit_and_freeze(split.train_records, split.manifest)
    lgbm = LightGBMTrainer().train(split)
    cal = CalibratorFitter.fit_on_validation(
        method="platt",
        val_records=split.val_records,
        split_manifest=split.manifest,
        base_model_artifact=lgbm,
        min_val_samples=15,
    )
    cmp_rep = compare_models_on_identical_test_set(
        test_records=split.test_records,
        split_manifest=split.manifest,
        historical_artifact=hist,
        spread_artifact=spread,
        lgbm_artifact=lgbm,
    )
    raw_test = LightGBMTrainer.predict_proba(lgbm, split.test_records)
    cal_test = CalibratorFitter.transform(cal, raw_test)
    rev = generate_calibration_review(
        records=split.test_records,
        uncalibrated_probs=raw_test,
        calibrated_probs=cal_test,
        is_synthetic_non_production=True,
        output_dir=tmp_path / "bundle_01",
    )

    bundle_dir = tmp_path / "bundle_01"
    pkg = package_experiment_bundle(
        bundle_dir=bundle_dir,
        bundle_id="synth_bundle_001",
        split_manifest=split.manifest,
        historical_artifact=hist,
        spread_artifact=spread,
        lgbm_artifact=lgbm,
        calibrator_artifact=cal,
        comparison_report=cmp_rep,
        calibration_review=rev,
    )

    assert pkg.is_synthetic_non_production is True
    assert pkg.feature_schema_version == "4.7_feature_schema_v1"
    assert (bundle_dir / "bundle_manifest.json").exists()
    for rel_name, expected_sha in pkg.file_checksums.items():
        fpath = bundle_dir / rel_name
        assert fpath.exists()
        assert hashlib.sha256(fpath.read_bytes()).hexdigest() == expected_sha

    manifest_raw = json.loads((bundle_dir / "bundle_manifest.json").read_text(encoding="utf-8"))
    assert manifest_raw["package_sha256"] == pkg.package_sha256
