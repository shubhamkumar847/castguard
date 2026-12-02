"""CASTGUARD Phase 6.6/6.7/6.8 — TRUST, CAUTION, and Fail-Closed ABSTAIN Decision Engine."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.runtime.decision.reason_codes import DEFAULT_REASON_CODE_REGISTRY
from backend.runtime.decision.threshold_policy import ThresholdPolicyArtifact

DECISION_ENGINE_VERSION = "6.6_6.8_decision_engine_v1"

DecisionState = Literal["TRUST", "CAUTION", "ABSTAIN"]
TRUST_EXACT_LABEL = "No elevated bust signal"
CAUTION_LABEL = "Elevated bust signal"
ABSTAIN_LABEL = "ABSTAIN — Insufficient or unapproved evidence"


class DecisionOutcome(BaseModel):
    """Pure policy evaluation result prior to evidence formatting & invariant gate."""

    model_config = ConfigDict(extra="forbid")

    decision_engine_version: str = DECISION_ENGINE_VERSION
    state: DecisionState
    abstained: bool
    p_bust: float | None = Field(default=None, ge=0.0, le=1.0)
    label: str
    reason_codes: list[str]
    policy_id: str | None = None
    policy_version: str | None = None
    summary_explanation: str


def evaluate_reliability_decision(
    *,
    calibrated_prob: float | None,
    is_calibrated: bool,
    policy: ThresholdPolicyArtifact | None,
    blocking_reason_codes: list[str] | None = None,
) -> DecisionOutcome:
    """Resolve TRUST / CAUTION / ABSTAIN strictly fail-closed."""
    blockers = list(dict.fromkeys(blocking_reason_codes or []))

    # Mandatory ABSTAIN on any upstream failure, missing calibration, non-finite/bad prob, or unapproved policy
    if blockers:
        return DecisionOutcome(
            state="ABSTAIN",
            abstained=True,
            p_bust=None,
            label=ABSTAIN_LABEL,
            reason_codes=blockers,
            policy_id=policy.policy_id if policy else None,
            policy_version=policy.policy_version if policy else None,
            summary_explanation=(
                "A supported reliability decision cannot be issued because blocking validation, "
                "compatibility, calibration, or policy requirements failed."
            ),
        )

    if not is_calibrated or calibrated_prob is None:
        return DecisionOutcome(
            state="ABSTAIN",
            abstained=True,
            p_bust=None,
            label=ABSTAIN_LABEL,
            reason_codes=["CALIBRATOR_MISSING"],
            policy_id=policy.policy_id if policy else None,
            policy_version=policy.policy_version if policy else None,
            summary_explanation="Calibrated BUST probability is unavailable; defaulting fail-closed to ABSTAIN.",
        )

    if not math.isfinite(calibrated_prob):
        return DecisionOutcome(
            state="ABSTAIN",
            abstained=True,
            p_bust=None,
            label=ABSTAIN_LABEL,
            reason_codes=["PREDICTION_NON_FINITE"],
            summary_explanation="Non-finite calibrated probability intercepted; defaulting to ABSTAIN.",
        )

    if calibrated_prob < 0.0 or calibrated_prob > 1.0:
        return DecisionOutcome(
            state="ABSTAIN",
            abstained=True,
            p_bust=None,
            label=ABSTAIN_LABEL,
            reason_codes=["PREDICTION_OUT_OF_RANGE"],
            summary_explanation="Out-of-range calibrated probability intercepted; defaulting to ABSTAIN.",
        )

    if policy is None:
        return DecisionOutcome(
            state="ABSTAIN",
            abstained=True,
            p_bust=None,
            label=ABSTAIN_LABEL,
            reason_codes=["POLICY_MISSING"],
            summary_explanation="Approved decision threshold policy is unavailable; failing closed to ABSTAIN.",
        )

    if policy.approval_status != "APPROVED":
        return DecisionOutcome(
            state="ABSTAIN",
            abstained=True,
            p_bust=None,
            label=ABSTAIN_LABEL,
            reason_codes=["POLICY_NOT_APPROVED"],
            policy_id=policy.policy_id,
            policy_version=policy.policy_version,
            summary_explanation=(
                "A supported reliability decision cannot be issued because the required decision policy has not been approved."
            ),
        )

    # Scored decision strictly bounded by validated calibrated p_bust and policy.theta_caution
    if calibrated_prob >= policy.theta_caution:
        code = "DECISION_ELEVATED_BUST_SIGNAL"
        DEFAULT_REASON_CODE_REGISTRY.get(code)
        return DecisionOutcome(
            state="CAUTION",
            abstained=False,
            p_bust=float(calibrated_prob),
            label=CAUTION_LABEL,
            reason_codes=[code],
            policy_id=policy.policy_id,
            policy_version=policy.policy_version,
            summary_explanation=(
                f"Calibrated BUST probability ({calibrated_prob:.4f}) meets or exceeds the policy "
                f"CAUTION threshold ({policy.theta_caution:.4f}). Forecast reliability is degraded; "
                "this signal evaluates forecast error risk only and is NOT an official flood or weather warning."
            ),
        )

    code = "DECISION_NO_ELEVATED_BUST_SIGNAL"
    DEFAULT_REASON_CODE_REGISTRY.get(code)
    return DecisionOutcome(
        state="TRUST",
        abstained=False,
        p_bust=float(calibrated_prob),
        label=TRUST_EXACT_LABEL,
        reason_codes=[code],
        policy_id=policy.policy_id,
        policy_version=policy.policy_version,
        summary_explanation=(
            f"The approved reliability policy did not identify an elevated BUST signal "
            f"(calibrated P(BUST)={calibrated_prob:.4f} < {policy.theta_caution:.4f}) for this supported input. "
            "TRUST does NOT guarantee forecast accuracy or flood/disaster safety."
        ),
    )
