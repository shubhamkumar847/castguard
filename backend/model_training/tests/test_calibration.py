"""Unit tests for Phase 5.6 validation-only probability calibration."""

from __future__ import annotations

import numpy as np
import pytest

from backend.model_training.calibration import CalibratorFitter
from backend.model_training.lightgbm_trainer import LightGBMTrainer
from backend.model_training.splitting import generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.pipelines.contracts import ContractValidationError


def test_platt_and_isotonic_fit_strictly_on_validation() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())
    lgbm_art = LightGBMTrainer().train(split)

    platt = CalibratorFitter.fit_on_validation(
        method="platt",
        val_records=split.val_records,
        split_manifest=split.manifest,
        base_model_artifact=lgbm_art,
        min_val_samples=15,
    )
    iso = CalibratorFitter.fit_on_validation(
        method="isotonic",
        val_records=split.val_records,
        split_manifest=split.manifest,
        base_model_artifact=lgbm_art,
        min_val_samples=15,
    )

    raw_test = LightGBMTrainer.predict_proba(lgbm_art, split.test_records)
    p_platt = CalibratorFitter.transform(platt, raw_test)
    p_iso = CalibratorFitter.transform(iso, raw_test)

    assert p_platt.shape == raw_test.shape
    assert p_iso.shape == raw_test.shape
    assert np.all((p_platt >= 0.0) & (p_platt <= 1.0))
    assert np.all((p_iso >= 0.0) & (p_iso <= 1.0))
    assert platt.val_partition_sha256 == split.manifest.val.partition_sha256
    assert iso.base_model_sha256 == lgbm_art.artifact_sha256


def test_calibrator_rejects_test_set_insufficient_or_single_class_val() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3)
    split = generate_chronological_split(samples, synthetic_split_policy())
    lgbm_art = LightGBMTrainer().train(split)

    # Passing test_records instead of val_records must fail closed
    with pytest.raises(ContractValidationError, match="VAL_PARTITION_MISMATCH"):
        CalibratorFitter.fit_on_validation(
            method="platt",
            val_records=split.test_records,
            split_manifest=split.manifest,
            base_model_artifact=lgbm_art,
            min_val_samples=5,
        )

    # Insufficient sample count threshold
    with pytest.raises(ContractValidationError, match="INSUFFICIENT_VAL_SAMPLES_FOR_CALIBRATION"):
        CalibratorFitter.fit_on_validation(
            method="platt",
            val_records=split.val_records,
            split_manifest=split.manifest,
            base_model_artifact=lgbm_art,
            min_val_samples=10000,
        )

    # Single-class validation labels rejected cleanly
    single_val = [r.model_copy(update={"y_bust": 1}) for r in split.val_records]
    single_split = generate_chronological_split(samples, synthetic_split_policy())
    single_val_split = single_split.model_copy(update={"val_records": single_val})
    from backend.model_training.splitting import _summarize_partition

    patched_manifest = single_val_split.manifest.model_copy(
        update={"val": _summarize_partition("val", single_val)}
    )
    bad_lgbm = lgbm_art.model_copy(update={"split_manifest_sha256": patched_manifest.manifest_sha256})
    with pytest.raises(ContractValidationError, match="SINGLE_CLASS_VAL_LABELS_FOR_CALIBRATION"):
        CalibratorFitter.fit_on_validation(
            method="isotonic",
            val_records=single_val,
            split_manifest=patched_manifest,
            base_model_artifact=bad_lgbm,
            min_val_samples=5,
        )
