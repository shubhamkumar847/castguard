"""Phase 6.10 — Provenance-grounded evidence & explanation separation tests."""

from __future__ import annotations

from pathlib import Path

from backend.runtime.decision.decision_engine import evaluate_reliability_decision
from backend.runtime.decision.threshold_policy import build_threshold_policy_artifact
from backend.runtime.evidence.evidence_builder import build_runtime_evidence
from backend.runtime.evidence.explanation_service import (
    FORBIDDEN_UNSAFE_PHRASES,
    build_structured_explanation,
)
from backend.runtime.inference.calibration_service import apply_runtime_calibration
from backend.runtime.inference.prediction_service import run_raw_model_prediction
from backend.runtime.safeguards.artifact_integrity import load_and_verify_runtime_bundle
from backend.runtime.validation.input_quality import validate_runtime_input
from backend.tests.runtime.test_input_quality import _valid_raw_payload

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_evidence_and_explanation_preserve_fact_vs_model_separation_and_provenance() -> None:
    req = validate_runtime_input(_valid_raw_payload()).normalized_request
    assert req is not None
    bundle = load_and_verify_runtime_bundle(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    ).bundle
    assert bundle is not None

    raw_out = run_raw_model_prediction(req, bundle)
    cal_out = apply_runtime_calibration(raw_out.raw_prob, bundle)
    pol = build_threshold_policy_artifact(
        policy_id="ev_pol",
        approval_status="APPROVED",
        c4_approved_by_owner=True,
        is_synthetic_non_production=True,
        theta_caution=0.50,
        selection_method="val",
        selection_rationale="test",
        validation_dataset_split="validation",
        target_version=bundle.model_artifact.target_version,
        calibration_version=bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )
    dec = evaluate_reliability_decision(
        calibrated_prob=cal_out.p_bust, is_calibrated=cal_out.calibrated, policy=pol
    )

    items, errs = build_runtime_evidence(
        request=req,
        features_ordered=raw_out.features_ordered,
        bundle=bundle,
        raw_prob=raw_out.raw_prob,
        decision=dec,
        is_synthetic=True,
    )
    assert errs == []
    categories = {it.category for it in items}
    assert {"direct_input_fact", "derived_feature", "model_calibrator_output", "policy_interpretation", "limitation"}.issubset(
        categories
    )

    expl = build_structured_explanation(decision=dec, evidence_items=items, is_synthetic=True)
    assert len(expl.direct_input_facts) == 1
    assert len(expl.derived_feature_facts) == 5
    assert len(expl.model_calibrator_outputs) == 1
    for banned in FORBIDDEN_UNSAFE_PHRASES:
        assert banned not in expl.summary_text.lower()


def test_missing_evidence_triggers_evidence_missing_required() -> None:
    dec = evaluate_reliability_decision(
        calibrated_prob=0.15,
        is_calibrated=True,
        policy=build_threshold_policy_artifact(
            policy_id="p",
            approval_status="APPROVED",
            c4_approved_by_owner=True,
            is_synthetic_non_production=True,
            theta_caution=0.5,
            selection_method="val",
            selection_rationale="t",
            validation_dataset_split="validation",
            target_version="4.1_target_spec_v1",
            calibration_version="5.6_probability_calibration_v1",
            uncertainty_notes="none",
        ),
    )
    items, errs = build_runtime_evidence(
        request=None,
        features_ordered={},
        bundle=None,
        raw_prob=None,
        decision=dec,
        is_synthetic=True,
    )
    assert "EVIDENCE_MISSING_REQUIRED" in errs
    assert len(items) == 1  # Limitation item only
