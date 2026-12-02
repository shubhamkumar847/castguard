"""Phase 6.6/6.7/6.8 — TRUST, CAUTION & ABSTAIN decision-state tests."""

from __future__ import annotations

from backend.runtime.decision.decision_engine import (
    TRUST_EXACT_LABEL,
    evaluate_reliability_decision,
)
from backend.runtime.decision.threshold_policy import build_threshold_policy_artifact


def _approved_test_policy(theta: float = 0.50):
    return build_threshold_policy_artifact(
        policy_id="test_pol",
        approval_status="APPROVED",
        c4_approved_by_owner=True,
        is_synthetic_non_production=True,
        theta_caution=theta,
        selection_method="validation",
        selection_rationale="test fixture",
        validation_dataset_split="validation",
        target_version="4.1_target_spec_v1",
        calibration_version="5.6_probability_calibration_v1",
        uncertainty_notes="synthetic",
    )


def test_trust_and_caution_boundary_and_safety_wording() -> None:
    pol = _approved_test_policy(theta=0.50)

    trust = evaluate_reliability_decision(calibrated_prob=0.12, is_calibrated=True, policy=pol)
    assert trust.state == "TRUST"
    assert trust.abstained is False
    assert trust.p_bust == 0.12
    assert trust.label == TRUST_EXACT_LABEL  # Exact wording: "No elevated bust signal"
    assert "does NOT guarantee forecast accuracy" in trust.summary_explanation
    assert "safe" not in trust.summary_explanation.lower().replace("safety", "")

    caution_exact = evaluate_reliability_decision(calibrated_prob=0.50, is_calibrated=True, policy=pol)
    assert caution_exact.state == "CAUTION"
    assert caution_exact.abstained is False
    assert caution_exact.p_bust == 0.50
    assert "DECISION_ELEVATED_BUST_SIGNAL" in caution_exact.reason_codes
    assert "NOT an official flood or weather warning" in caution_exact.summary_explanation


def test_mandatory_abstain_never_exposes_probability() -> None:
    pol = _approved_test_policy()

    r_block = evaluate_reliability_decision(
        calibrated_prob=0.10, is_calibrated=True, policy=pol, blocking_reason_codes=["SCOPE_UNSUPPORTED_LEAD"]
    )
    assert r_block.state == "ABSTAIN" and r_block.abstained is True and r_block.p_bust is None

    r_uncal = evaluate_reliability_decision(calibrated_prob=0.10, is_calibrated=False, policy=pol)
    assert r_uncal.state == "ABSTAIN" and r_uncal.abstained is True and r_uncal.p_bust is None

    unapproved = build_threshold_policy_artifact(
        policy_id="prop",
        approval_status="PROPOSED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.50,
        selection_method="unset",
        selection_rationale="open c4",
        validation_dataset_split="validation",
        target_version="4.1_target_spec_v1",
        calibration_version="5.6_probability_calibration_v1",
        uncertainty_notes="c4 open",
    )
    r_prop = evaluate_reliability_decision(calibrated_prob=0.05, is_calibrated=True, policy=unapproved)
    assert r_prop.state == "ABSTAIN" and r_prop.abstained is True and r_prop.p_bust is None
    assert "POLICY_NOT_APPROVED" in r_prop.reason_codes
