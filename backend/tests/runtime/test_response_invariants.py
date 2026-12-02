"""Phase 6.11 — Global response invariant boundary tests (all 10 explicit safety scenarios)."""

from __future__ import annotations

import datetime as dt

import pytest

from backend.pipelines.contracts import ContractValidationError
from backend.runtime.contracts.runtime_response import RuntimeDecisionResponse
from backend.runtime.decision.decision_engine import ABSTAIN_LABEL, TRUST_EXACT_LABEL
from backend.runtime.evidence.evidence_builder import EvidenceItem
from backend.runtime.evidence.explanation_service import StructuredExplanation
from backend.runtime.safeguards.response_invariants import enforce_response_invariants
from backend.runtime.validation.input_quality import validate_runtime_input
from backend.runtime.validation.scope_validator import validate_supported_scope
from backend.tests.runtime.test_input_quality import _valid_raw_payload


def _base_valid_resp(*, state: str = "TRUST", abstained: bool = False, p_bust: float | None = 0.15) -> RuntimeDecisionResponse:
    inp = validate_runtime_input(_valid_raw_payload())
    assert inp.normalized_request is not None
    scope = validate_supported_scope(inp.normalized_request)
    ev = [
        EvidenceItem(
            evidence_id="EV-INP-001",
            category="direct_input_fact",
            source_field="member_precip_mm",
            observed_value={"c00": 12.0},
            unit="mm/day",
            timestamp_utc="2019-07-08T00:00:00+00:00",
            validation_status="VALIDATED",
            interpretation="ok",
            provenance_ref="req",
        ),
        EvidenceItem(
            evidence_id="EV-MOD-001",
            category="model_calibrator_output",
            source_field="calibrated_p_bust",
            observed_value={"calibrated_p_bust": 0.15},
            unit="probability",
            timestamp_utc="2019-07-08T00:00:00+00:00",
            validation_status="COMPUTED",
            interpretation="model",
            provenance_ref="model|cal",
        ),
    ]
    expl = StructuredExplanation(
        direct_input_facts=["ok"],
        derived_feature_facts=["ok"],
        model_calibrator_outputs=["ok"],
        policy_interpretation="ok",
        limitations=["lim"],
        summary_text="Evaluated forecast reliability cleanly.",
    )
    return RuntimeDecisionResponse.model_construct(
        state=state,
        abstained=abstained,
        p_bust=p_bust,
        label=ABSTAIN_LABEL if state == "ABSTAIN" else TRUST_EXACT_LABEL,
        reason_codes=["POLICY_NOT_APPROVED"] if state == "ABSTAIN" else ["DECISION_NO_ELEVATED_BUST_SIGNAL"],
        explanation="Safe explanation.",
        structured_explanation=expl,
        evidence=ev,
        input_validation=inp,
        scope_validation=scope,
        compatibility=None,
        model_id="lightgbm_classifier",
        model_version="v1",
        target_version="4.1_target_spec_v1",
        calibrator_version="5.6_probability_calibration_v1",
        policy_id="pol",
        policy_version="6.5_threshold_policy_v1",
        artifact_provenance={"is_synthetic_non_production": True},
        input_provenance_sha256="a" * 64,
        decision_timestamp_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        is_synthetic_non_production=True,
        limitations=["lim"],
    )


def test_global_response_invariants_all_10_mandatory_checks() -> None:
    # 1. Valid ABSTAIN + abstained=True + p_bust=None passes
    r1 = _base_valid_resp(state="ABSTAIN", abstained=True, p_bust=None)
    assert enforce_response_invariants(r1).state == "ABSTAIN"

    # 2. ABSTAIN + non-null probability -> REJECT
    r2 = _base_valid_resp(state="ABSTAIN", abstained=True, p_bust=0.25)
    with pytest.raises(ContractValidationError, match="ABSTAIN must set p_bust=None"):
        enforce_response_invariants(r2)

    # 3. TRUST + null probability -> REJECT
    r3 = _base_valid_resp(state="TRUST", abstained=False, p_bust=None)
    with pytest.raises(ContractValidationError, match="requires finite p_bust"):
        enforce_response_invariants(r3, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=True)

    # 4. CAUTION + NaN probability -> REJECT
    r4 = _base_valid_resp(state="CAUTION", abstained=False, p_bust=float("nan"))
    r4.reason_codes = ["DECISION_ELEVATED_BUST_SIGNAL"]
    with pytest.raises(ContractValidationError, match="requires finite p_bust"):
        enforce_response_invariants(r4, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=True)

    # 5. TRUST + abstained=True -> REJECT
    r5 = _base_valid_resp(state="TRUST", abstained=True, p_bust=0.1)
    with pytest.raises(ContractValidationError, match="cannot have abstained=True"):
        enforce_response_invariants(r5, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=True)

    # 6. CAUTION + abstained=True -> REJECT
    r6 = _base_valid_resp(state="CAUTION", abstained=True, p_bust=0.8)
    r6.reason_codes = ["DECISION_ELEVATED_BUST_SIGNAL"]
    with pytest.raises(ContractValidationError, match="cannot have abstained=True"):
        enforce_response_invariants(r6, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=True)

    # 7. Scored state + probability below zero -> REJECT
    r7 = _base_valid_resp(state="TRUST", abstained=False, p_bust=-0.05)
    with pytest.raises(ContractValidationError, match="requires finite p_bust in"):
        enforce_response_invariants(r7, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=True)

    # 8. Scored state + probability above one -> REJECT
    r8 = _base_valid_resp(state="CAUTION", abstained=False, p_bust=1.05)
    r8.reason_codes = ["DECISION_ELEVATED_BUST_SIGNAL"]
    with pytest.raises(ContractValidationError, match="requires finite p_bust in"):
        enforce_response_invariants(r8, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=True)

    # 9. Scored state without compatible calibration -> REJECT
    r9 = _base_valid_resp(state="TRUST", abstained=False, p_bust=0.2)
    with pytest.raises(ContractValidationError, match="without verified calibration"):
        enforce_response_invariants(r9, calibrated_confirmed=False, compatible_confirmed=True, policy_approved_confirmed=True)

    # 10. Scored state without approved threshold policy -> REJECT
    r10 = _base_valid_resp(state="TRUST", abstained=False, p_bust=0.2)
    with pytest.raises(ContractValidationError, match="without approved threshold policy"):
        enforce_response_invariants(r10, calibrated_confirmed=True, compatible_confirmed=True, policy_approved_confirmed=False)

    # 11. Local filesystem path or traceback leakage in response -> REJECT (Phase 6 Remediation REM-01)
    r_path = _base_valid_resp(state="ABSTAIN", abstained=True, p_bust=None)
    r_path.explanation = r"Failed loading D:\secret\local\model.json"
    with pytest.raises(ContractValidationError, match="filesystem path"):
        enforce_response_invariants(r_path)

    r_tb = _base_valid_resp(state="ABSTAIN", abstained=True, p_bust=None)
    r_tb.explanation = "Traceback (most recent call last): File..."
    with pytest.raises(ContractValidationError, match="stack trace or sensitive"):
        enforce_response_invariants(r_tb)
