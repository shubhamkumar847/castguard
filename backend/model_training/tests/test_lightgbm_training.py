"""Unit tests for Phase 5.4 governance-gated LightGBM training."""

from __future__ import annotations

import numpy as np
import pytest

from backend.model_training.lightgbm_trainer import (
    APPROVED_MODEL_INPUT_FEATURES,
    LightGBMTrainer,
    load_lightgbm_config,
)
from backend.model_training.splitting import SplitPolicyConfig, generate_chronological_split
from backend.model_training.tests.synthetic_fixtures import (
    make_synthetic_samples,
    synthetic_split_policy,
)
from backend.pipelines.contracts import BlockedDecisionError, ContractValidationError


def test_lightgbm_config_loads_and_is_marked_proposed() -> None:
    cfg = load_lightgbm_config()
    assert cfg.status == "PROPOSED"
    assert cfg.approval_id == "P5-LGBM-CFG"
    assert cfg.feature_schema_version == "4.7_feature_schema_v1"
    assert len(APPROVED_MODEL_INPUT_FEATURES) == 19


def test_lightgbm_trains_deterministically_on_synthetic_and_excludes_quality_metadata() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3, include_missing_labels=True)
    split = generate_chronological_split(samples, synthetic_split_policy())

    trainer = LightGBMTrainer()
    a1 = trainer.train(split)
    a2 = trainer.train(split)

    assert a1.artifact_sha256 == a2.artifact_sha256
    assert a1.booster_model_str == a2.booster_model_str
    assert a1.is_synthetic_non_production is True
    assert a1.config_status == "PROPOSED"
    assert a1.feature_names == APPROVED_MODEL_INPUT_FEATURES
    assert "feature_status" not in a1.feature_names
    assert "valid_member_count" not in a1.feature_names
    assert len(a1.imputer_medians) == len(APPROVED_MODEL_INPUT_FEATURES)
    assert "not causal" in a1.feature_importance_disclaimer.lower()

    probs = LightGBMTrainer.predict_proba(a1, split.test_records)
    assert probs.shape == (len(split.test_records),)
    assert np.all(np.isfinite(probs))
    assert np.all((probs >= 0.0) & (probs <= 1.0))


def test_lightgbm_production_gate_blocks_without_owner_approvals() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=3)
    split = generate_chronological_split(samples, synthetic_split_policy())
    # Simulate non-synthetic manifest carrying APPROVED policy to hit trainer gate specifically
    non_synth_manifest = split.manifest.model_copy(
        update={"is_synthetic_non_production": False, "policy_status": "APPROVED"}
    )
    non_synth_split = split.model_copy(update={"manifest": non_synth_manifest})

    trainer = LightGBMTrainer()
    with pytest.raises(BlockedDecisionError, match="C4_C5_OPEN"):
        trainer.train(non_synth_split, c4_approved=False, c5_approved=False)

    with pytest.raises(BlockedDecisionError, match="LGBM_CONFIG_PROPOSED_ONLY"):
        trainer.train(
            non_synth_split,
            c4_approved=True,
            c5_approved=True,
            owner_config_approved=False,
        )

    with pytest.raises(BlockedDecisionError, match="INSUFFICIENT_TRAIN_SAMPLES"):
        trainer.train(
            non_synth_split,
            c4_approved=True,
            c5_approved=True,
            owner_config_approved=True,
        )


def test_lightgbm_fails_on_single_class_validation() -> None:
    samples = make_synthetic_samples(n_days=90, cells_per_day=2)
    split = generate_chronological_split(samples, synthetic_split_policy())
    single_val = [r.model_copy(update={"y_bust": 0}) for r in split.val_records]
    bad_split = split.model_copy(update={"val_records": single_val})
    with pytest.raises(ContractValidationError, match="SINGLE_CLASS_LABELS"):
        LightGBMTrainer().train(bad_split)
