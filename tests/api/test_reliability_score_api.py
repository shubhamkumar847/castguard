"""Test 4 & Critical Invariants — POST /api/v1/reliability/score verification."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from backend.app.repositories.case_repository import TrustedCaseRepository
from backend.app.schemas.reliability import ReliabilityScoreRequest
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.pipelines.contracts import ContractValidationError
from backend.runtime.contracts.runtime_response import RuntimeDecisionResponse
from backend.runtime.decision.decision_engine import CAUTION_LABEL, TRUST_EXACT_LABEL
from backend.runtime.evidence.explanation_service import StructuredExplanation
from backend.runtime.validation.input_quality import InputValidationResult
from backend.runtime.decision.threshold_policy import (
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
)
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.runtime.safeguards.artifact_integrity import ArtifactIntegrityOutcome
from backend.runtime.safeguards.response_invariants import enforce_response_invariants
from backend.tests.phase7.test_case_repository import _sample_sealed_case
from tests.api.conftest import (
    SYNTH_BUNDLE_DIR,
    assert_no_sensitive_or_path_leak,
    assert_reliability_invariants,
    valid_inline_score_payload,
)


@pytest.mark.live
def test_live_score_unknown_case_returns_404_case_not_found(live_client: httpx.Client) -> None:
    payload = {
        "case_id": "CASE-EXAMPLE-001",
        "expected_feature_schema_version": "4.7_feature_schema_v1",
    }
    resp = live_client.post(
        "/api/v1/reliability/score",
        json=payload,
        headers={"X-Correlation-ID": "api-test-unknown-001"},
    )
    assert resp.status_code == 404
    assert resp.headers.get("X-Correlation-ID") == "api-test-unknown-001"
    body = resp.json()
    assert body["status"] == "error"
    assert body["code"] == "CASE_NOT_FOUND"
    assert body["correlation_id"] == "api-test-unknown-001"
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
@pytest.mark.parametrize(
    "bad_case_id",
    ["", "ab", "../secret/case", r"D:\temp\case", "case/sub", "case with space"],
)
def test_live_score_invalid_case_id_returns_422(live_client: httpx.Client, bad_case_id: str) -> None:
    resp = live_client.post("/api/v1/reliability/score", json={"case_id": bad_case_id})
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "error"
    assert body["code"] == "VALIDATION_ERROR"
    assert body.get("correlation_id")
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
def test_live_score_missing_case_id_returns_422(live_client: httpx.Client) -> None:
    resp = live_client.post(
        "/api/v1/reliability/score",
        json={"expected_feature_schema_version": "4.7_feature_schema_v1"},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "error"
    assert body["code"] == "VALIDATION_ERROR"
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
def test_live_score_wrong_schema_version_handling(live_client: httpx.Client) -> None:
    # Syntax-invalid schema version fails strict Pydantic validation (422)
    r_bad_pattern = live_client.post(
        "/api/v1/reliability/score",
        json={"case_id": "CASE-EXAMPLE-001", "expected_feature_schema_version": "bad schema!"},
    )
    assert r_bad_pattern.status_code == 422
    assert r_bad_pattern.json()["code"] == "VALIDATION_ERROR"

    # Syntax-valid schema version on unregistered case still rejects unknown case cleanly (404)
    r_unregistered = live_client.post(
        "/api/v1/reliability/score",
        json={"case_id": "CASE-EXAMPLE-001", "expected_feature_schema_version": "wrong_schema_v99"},
    )
    assert r_unregistered.status_code == 404
    assert r_unregistered.json()["code"] == "CASE_NOT_FOUND"
    assert_no_sensitive_or_path_leak(r_unregistered.json())


@pytest.mark.live
def test_live_score_malformed_json_returns_400(live_client: httpx.Client) -> None:
    resp = live_client.post(
        "/api/v1/reliability/score",
        content=b"{malformed json payload",
        headers={"Content-Type": "application/json", "X-Correlation-ID": "api-test-malformed"},
    )
    assert resp.status_code == 400
    body = resp.json()
    assert body["status"] == "error"
    assert body["code"] == "MALFORMED_JSON"
    assert body["correlation_id"] == "api-test-malformed"
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
@pytest.mark.parametrize(
    "raw_body,headers",
    [
        (b"", {"Content-Type": "application/json"}),
        (b"", {}),
        (b"{}", {"Content-Type": "application/json"}),
    ],
)
def test_live_score_empty_request_body_returns_422(
    live_client: httpx.Client,
    raw_body: bytes,
    headers: dict[str, str],
) -> None:
    resp = live_client.post("/api/v1/reliability/score", content=raw_body, headers=headers)
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "error"
    assert body["code"] == "VALIDATION_ERROR"
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
def test_live_score_inline_causal_payload_fails_closed_abstain(live_client: httpx.Client) -> None:
    readiness = live_client.get("/api/v1/reliability/readiness").json()
    resp = live_client.post("/api/v1/reliability/score", json=valid_inline_score_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    if not readiness["scoring_ready"]:
        assert body["state"] == "ABSTAIN"
        assert "ARTIFACT_MISSING" in body["reason_codes"] or "POLICY_NOT_APPROVED" in body["reason_codes"]
    assert_reliability_invariants(body)
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.live
def test_live_score_registered_synthetic_replay_case(live_client: httpx.Client) -> None:
    readiness = live_client.get("/api/v1/reliability/readiness").json()
    if readiness.get("registered_cases_count", 0) == 0:
        pytest.skip("SKIPPED — NO REGISTERED TRUSTED SYNTHETIC CASE")

    # Only executed if a legitimate manifest is registered in the running server
    resp = live_client.post(
        "/api/v1/reliability/score",
        json={"case_id": "CASE-SYNTH-001", "expected_feature_schema_version": "4.7_feature_schema_v1"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert_reliability_invariants(body)


@pytest.mark.isolated
def test_isolated_score_schema_version_mismatch_abstains(isolated_app_factory) -> None:
    case = _sample_sealed_case(case_id="CASE-SYNTH-SCHEMA-001")
    repo = TrustedCaseRepository(cases=[case])
    loader = TrustedModelLoader(SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True)
    integrity, _ = loader.load_verified()
    assert integrity.bundle is not None

    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository=repo,
            phase6_integrity=integrity,
            phase6_policy=load_threshold_policy_yaml(),
            phase6_allow_synthetic_test=True,
        )
    ) as client:
        resp = client.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-SYNTH-SCHEMA-001", "expected_feature_schema_version": "4.99_other"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["state"] == "ABSTAIN"
        assert "SCHEMA_MISMATCH" in body["reason_codes"]
        assert_reliability_invariants(body)


@pytest.mark.isolated
def test_isolated_score_missing_model_or_calibrator_fails_closed_abstain(
    isolated_app_factory,
    tmp_path: Path,
) -> None:
    case = _sample_sealed_case(case_id="CASE-SYNTH-ART-001")
    repo = TrustedCaseRepository(cases=[case])

    # Simulate missing calibrator on a temporary copy without altering real artifacts
    bundle_copy = tmp_path / "bundle_missing_cal"
    shutil.copytree(SYNTH_BUNDLE_DIR, bundle_copy)
    (bundle_copy / "calibrator.json").unlink()
    loader_missing_cal = TrustedModelLoader(
        bundle_copy, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )
    cal_integrity, _ = loader_missing_cal.load_verified()
    assert not cal_integrity.valid and "ARTIFACT_MISSING" in cal_integrity.reason_codes

    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository=repo,
            phase6_integrity=cal_integrity,
            phase6_policy=load_threshold_policy_yaml(),
        )
    ) as client_cal:
        r_cal = client_cal.post("/api/v1/reliability/score", json={"case_id": "CASE-SYNTH-ART-001"})
        assert r_cal.status_code == 200
        b_cal = r_cal.json()
        assert b_cal["state"] == "ABSTAIN"
        assert "ARTIFACT_MISSING" in b_cal["reason_codes"]
        assert_reliability_invariants(b_cal)

    # Simulate missing model artifact via explicit integrity outcome
    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository=repo,
            phase6_integrity=ArtifactIntegrityOutcome(
                valid=False,
                reason_codes=["ARTIFACT_MISSING"],
                mismatch_details=["Simulated missing model file."],
            ),
            phase6_policy=load_threshold_policy_yaml(),
        )
    ) as client_mod:
        r_mod = client_mod.post("/api/v1/reliability/score", json={"case_id": "CASE-SYNTH-ART-001"})
        assert r_mod.status_code == 200
        b_mod = r_mod.json()
        assert b_mod["state"] == "ABSTAIN"
        assert "ARTIFACT_MISSING" in b_mod["reason_codes"]
        assert_reliability_invariants(b_mod)


@pytest.mark.isolated
def test_isolated_score_synthetic_replay_abstain_trust_and_caution_invariants(isolated_app_factory) -> None:
    case = _sample_sealed_case(case_id="CASE-SYNTH-REPLAY-001")
    repo = TrustedCaseRepository(cases=[case])
    loader = TrustedModelLoader(SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True)
    integrity, _ = loader.load_verified()
    assert integrity.bundle is not None

    # 1. Production-gated default -> ABSTAIN with full provenance
    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository=repo,
            phase6_policy=load_threshold_policy_yaml(),
        )
    ) as client_abs:
        r_abs = client_abs.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-SYNTH-REPLAY-001", "expected_feature_schema_version": "4.7_feature_schema_v1"},
        )
        assert r_abs.status_code == 200
        b_abs = r_abs.json()
        assert b_abs["case_id"] == "CASE-SYNTH-REPLAY-001"
        assert b_abs["state"] == "ABSTAIN"
        assert b_abs["provenance"]["source"]["case_id"] == "CASE-SYNTH-REPLAY-001"
        assert_reliability_invariants(b_abs)

    # 2. Authorized synthetic test TRUST & CAUTION invariants
    def _build_policy(theta: float):
        return build_threshold_policy_artifact(
            policy_id="synth_invariant_pol",
            approval_status="APPROVED",
            c4_approved_by_owner=False,
            is_synthetic_non_production=True,
            theta_caution=theta,
            selection_method="validation",
            selection_rationale="api invariant test",
            validation_dataset_split="validation",
            target_version=integrity.bundle.model_artifact.target_version,
            calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
            uncertainty_notes="synthetic",
        )

    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository=repo,
            phase6_integrity=integrity,
            phase6_policy=_build_policy(0.99),
            phase6_allow_synthetic_test=True,
            phase6_allow_test_policy=True,
        )
    ) as client_trust:
        r_trust = client_trust.post("/api/v1/reliability/score", json={"case_id": "CASE-SYNTH-REPLAY-001"})
        assert r_trust.status_code == 200
        b_trust = r_trust.json()
        assert b_trust["state"] == "TRUST"
        assert b_trust["label"] == TRUST_EXACT_LABEL
        assert b_trust["is_synthetic_non_production"] is True
        assert_reliability_invariants(b_trust)

    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            case_repository=repo,
            phase6_integrity=integrity,
            phase6_policy=_build_policy(0.001),
            phase6_allow_synthetic_test=True,
            phase6_allow_test_policy=True,
        )
    ) as client_caution:
        r_cau = client_caution.post("/api/v1/reliability/score", json={"case_id": "CASE-SYNTH-REPLAY-001"})
        assert r_cau.status_code == 200
        b_cau = r_cau.json()
        assert b_cau["state"] == "CAUTION"
        assert b_cau["label"] == CAUTION_LABEL
        assert_reliability_invariants(b_cau)


@pytest.mark.isolated
def test_isolated_rejects_nan_infinity_and_contradictory_states() -> None:
    # NaN & Inf precipitation rejected strictly by schema validator
    for bad_val in (math.nan, math.inf, -math.inf):
        with pytest.raises(ValidationError):
            ReliabilityScoreRequest(**valid_inline_score_payload(
                member_precip_mm={"c00": bad_val, "p01": 1.0, "p02": 1.0, "p03": 1.0, "p04": 1.0}
            ))

    base_validation = InputValidationResult(valid=True, validation_status="PASSED")
    base_expl = StructuredExplanation(
        direct_input_facts=[],
        derived_feature_facts=[],
        model_calibrator_outputs=[],
        policy_interpretation="test",
        limitations=["test"],
        summary_text="test",
    )

    # ABSTAIN with fabricated numeric p_bust blocked by response invariants
    bad_abstain = RuntimeDecisionResponse(
        state="ABSTAIN",
        abstained=True,
        p_bust=0.15,
        label="ABSTAIN — Insufficient or unapproved evidence",
        reason_codes=["ARTIFACT_MISSING"],
        explanation="Blocked.",
        structured_explanation=base_expl,
        evidence=[],
        input_validation=base_validation,
        input_provenance_sha256="a" * 64,
        decision_timestamp_utc="2026-12-03T00:00:00Z",
        is_synthetic_non_production=True,
        limitations=["test"],
    )
    with pytest.raises(ContractValidationError, match="ABSTAIN must set p_bust=None"):
        enforce_response_invariants(bad_abstain)

    # TRUST with abstained=True blocked by response invariants
    bad_trust = RuntimeDecisionResponse(
        state="TRUST",
        abstained=True,
        p_bust=None,
        label=TRUST_EXACT_LABEL,
        reason_codes=["DECISION_NO_ELEVATED_BUST_SIGNAL"],
        explanation="Contradiction.",
        structured_explanation=base_expl,
        evidence=[],
        input_validation=base_validation,
        input_provenance_sha256="a" * 64,
        decision_timestamp_utc="2026-12-03T00:00:00Z",
        is_synthetic_non_production=True,
        limitations=["test"],
    )
    with pytest.raises(ContractValidationError, match="cannot have abstained=True"):
        enforce_response_invariants(
            bad_trust,
            calibrated_confirmed=True,
            compatible_confirmed=True,
            policy_approved_confirmed=True,
        )
