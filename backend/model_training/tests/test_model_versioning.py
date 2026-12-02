"""Unit tests for Phase 5.10 immutable model versioning & lineage registry."""

from __future__ import annotations

from pathlib import Path

import pytest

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
from backend.model_training.versioning import ImmutableModelRegistry
from backend.pipelines.contracts import ContractValidationError


def _create_packaged_bundle(bundle_dir: Path):
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())
    hist = HistoricalBaselineEstimator.fit(split.train_records, split.manifest)
    spread = SpreadOnlyBaselineEstimator().fit_and_freeze(split.train_records, split.manifest)
    lgbm = LightGBMTrainer().train(split)
    cal = CalibratorFitter.fit_on_validation(
        method="isotonic",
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
        output_dir=bundle_dir,
    )
    return package_experiment_bundle(
        bundle_dir=bundle_dir,
        bundle_id="synth_v0",
        split_manifest=split.manifest,
        historical_artifact=hist,
        spread_artifact=spread,
        lgbm_artifact=lgbm,
        calibrator_artifact=cal,
        comparison_report=cmp_rep,
        calibration_review=rev,
    )


def test_immutable_registry_blocks_overwrite_and_detects_tampering(tmp_path: Path) -> None:
    bundle_dir = tmp_path / "bundle_v0"
    pkg = _create_packaged_bundle(bundle_dir)
    registry = ImmutableModelRegistry(tmp_path / "registry.json")

    rec = registry.register_bundle(
        model_version_tag="v0.1.0-synth",
        bundle_manifest=pkg,
        bundle_dir=bundle_dir,
    )
    assert rec.approval_status == "PROPOSED_SYNTHETIC"
    assert registry.load_and_verify("v0.1.0-synth").record_sha256 == rec.record_sha256

    # Re-registering same immutable version tag must fail
    with pytest.raises(ContractValidationError, match="IMMUTABLE_VERSION_EXISTS"):
        registry.register_bundle(
            model_version_tag="v0.1.0-synth",
            bundle_manifest=pkg,
            bundle_dir=bundle_dir,
        )

    # Incompatible schema or target assertions must fail closed
    with pytest.raises(ContractValidationError, match="SCHEMA_INCOMPATIBLE"):
        registry.load_and_verify("v0.1.0-synth", expected_feature_schema="4.99_bad_schema")

    with pytest.raises(ContractValidationError, match="TARGET_INCOMPATIBLE"):
        registry.load_and_verify("v0.1.0-synth", expected_target_version="4.99_bad_target")

    # Tampering a file on disk must fail checksum verification
    (bundle_dir / "calibrator.json").write_text('{"tampered": true}', encoding="utf-8")
    with pytest.raises(ContractValidationError, match="CHECKSUM_MISMATCH"):
        registry.load_and_verify("v0.1.0-synth")
