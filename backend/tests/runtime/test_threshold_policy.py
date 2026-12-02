"""Phase 6.5 — Threshold policy loading, C4 gating & validation-only lineage tests."""

from __future__ import annotations

from pathlib import Path

from backend.runtime.decision.threshold_policy import (
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
    validate_threshold_policy,
)
from backend.runtime.safeguards.artifact_integrity import load_and_verify_runtime_bundle

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_default_threshold_policy_is_proposed_and_blocks_while_c4_open() -> None:
    policy = load_threshold_policy_yaml()
    assert policy.approval_status == "PROPOSED"
    assert policy.c4_approved_by_owner is False
    assert policy.is_synthetic_non_production is True

    prod_res = validate_threshold_policy(policy, runtime_mode="production", c4_approved_gate=False)
    assert prod_res.valid is False
    assert "POLICY_NOT_APPROVED" in prod_res.reason_codes

    miss_res = validate_threshold_policy(None)
    assert miss_res.valid is False
    assert "POLICY_MISSING" in miss_res.reason_codes


def test_threshold_policy_enforces_validation_lineage_integrity_and_versions() -> None:
    bundle = load_and_verify_runtime_bundle(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    ).bundle
    assert bundle is not None

    # Test-tuned policy MUST be rejected
    test_tuned = build_threshold_policy_artifact(
        policy_id="bad_split",
        approval_status="APPROVED",
        c4_approved_by_owner=True,
        is_synthetic_non_production=True,
        theta_caution=0.5,
        selection_method="val",
        selection_rationale="test",
        validation_dataset_split="test",
        target_version=bundle.model_artifact.target_version,
        calibration_version=bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="none",
    )
    res_split = validate_threshold_policy(
        test_tuned, bundle=bundle, runtime_mode="synthetic_test", allow_synthetic_test_policy=True
    )
    assert res_split.valid is False
    assert "POLICY_INVALID_CONFIG" in res_split.reason_codes

    # Target & calibration version mismatches
    wrong_target = build_threshold_policy_artifact(
        policy_id="bad_tgt",
        approval_status="APPROVED",
        c4_approved_by_owner=True,
        is_synthetic_non_production=True,
        theta_caution=0.5,
        selection_method="val",
        selection_rationale="test",
        validation_dataset_split="validation",
        target_version="4.99_other",
        calibration_version="5.99_other",
        uncertainty_notes="none",
    )
    res_mm = validate_threshold_policy(
        wrong_target, bundle=bundle, runtime_mode="synthetic_test", allow_synthetic_test_policy=True
    )
    assert res_mm.valid is False
    assert "TARGET_INCOMPATIBLE" in res_mm.reason_codes
    assert "POLICY_VERSION_MISMATCH" in res_mm.reason_codes

    # Tampered SHA-256
    tampered = wrong_target.model_copy(update={"theta_caution": 0.77})
    res_tamper = validate_threshold_policy(tampered)
    assert res_tamper.valid is False
    assert "POLICY_INVALID_CONFIG" in res_tamper.reason_codes

    # Valid synthetic test-mode policy opt-in works cleanly
    ok_pol = build_threshold_policy_artifact(
        policy_id="synth_test_pol",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.55,
        selection_method="synthetic_val",
        selection_rationale="software test only",
        validation_dataset_split="validation",
        validation_split_manifest_sha256=bundle.split_manifest.manifest_sha256,
        target_version=bundle.model_artifact.target_version,
        calibration_version=bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )
    assert (
        validate_threshold_policy(
            ok_pol, bundle=bundle, runtime_mode="synthetic_test", allow_synthetic_test_policy=True
        ).valid
        is True
    )
