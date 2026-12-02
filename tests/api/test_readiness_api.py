"""Test 2 — GET /api/v1/reliability/readiness component and governance checks."""

from __future__ import annotations

import httpx
import pytest

from backend.app.repositories.case_repository import TrustedCaseRepository
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.runtime.decision.threshold_policy import build_threshold_policy_artifact
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.tests.phase7.test_case_repository import _sample_sealed_case
from tests.api.conftest import SYNTH_BUNDLE_DIR, assert_no_sensitive_or_path_leak

EXPECTED_READINESS_FIELDS = {
    "service_status",
    "ready_for_calibrated_scoring",
    "fallback_mode",
    "c4_approved",
    "c5_approved",
    "model_loaded",
    "calibration_loaded",
    "model_version",
    "calibration_version",
    "reason",
    "safety_notice",
    "status",
    "api",
    "case_repository",
    "model",
    "calibrator",
    "threshold_policy",
    "scoring_ready",
    "registered_cases_count",
}


@pytest.mark.live
def test_live_readiness_schema_and_fail_closed_invariants(live_client: httpx.Client) -> None:
    health = live_client.get("/api/v1/health")
    resp = live_client.get("/api/v1/reliability/readiness")
    assert health.status_code == 200
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert EXPECTED_READINESS_FIELDS.issubset(body.keys())
    assert body["api"] == "healthy"
    assert isinstance(body["registered_cases_count"], int) and not isinstance(body["registered_cases_count"], bool)
    assert body["registered_cases_count"] >= 0
    assert body["fallback_mode"] == "FAIL_CLOSED_ABSTAIN"
    assert "not a flood warning" in body["safety_notice"].lower()

    # Dynamically derive expectation from live governance & artifact state
    gates_approved = bool(body["c4_approved"] and body["c5_approved"])
    artifacts_loaded = bool(body["model_loaded"] and body["calibration_loaded"])
    policy_approved = body["threshold_policy"] == "approved"

    if not (gates_approved and artifacts_loaded and policy_approved):
        assert body["scoring_ready"] is False
        assert body["ready_for_calibrated_scoring"] is False
        assert body["status"] == "not_ready"
        assert body["service_status"] == "degraded_fail_closed_abstain"
    else:
        assert body["scoring_ready"] is True
        assert body["status"] == "ready"

    if not body["model_loaded"]:
        assert body["model"] == "unavailable"
        assert body["model_version"] is None
    if not body["calibration_loaded"]:
        assert body["calibrator"] == "unavailable"
        assert body["calibration_version"] is None

    # API liveness remains independent of scoring readiness
    assert health.json()["status"] == "healthy"
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.isolated
def test_isolated_readiness_transitions_only_with_verified_synthetic_test_state(isolated_app_factory) -> None:
    loader = TrustedModelLoader(SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True)
    integrity, _ = loader.load_verified()
    assert integrity.bundle is not None

    policy = build_threshold_policy_artifact(
        policy_id="api_readiness_synth_pol",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.5,
        selection_method="validation",
        selection_rationale="isolated readiness verification",
        validation_dataset_split="validation",
        target_version=integrity.bundle.model_artifact.target_version,
        calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )
    repo = TrustedCaseRepository(cases=[_sample_sealed_case(case_id="CASE-SYNTH-001")])

    with isolated_app_factory(
        artifact_state=RuntimeArtifactState(
            phase6_integrity=integrity,
            phase6_policy=policy,
            phase6_allow_synthetic_test=True,
            phase6_allow_test_policy=True,
            case_repository=repo,
        )
    ) as client:
        rd = client.get("/api/v1/reliability/readiness")
        assert rd.status_code == 200
        body = rd.json()
        assert body["c4_approved"] is False
        assert body["c5_approved"] is False
        assert body["model_loaded"] is True
        assert body["calibration_loaded"] is True
        assert body["model"] == "ready"
        assert body["calibrator"] == "ready"
        assert body["threshold_policy"] == "approved"
        assert body["scoring_ready"] is True
        assert body["status"] == "ready"
        assert body["registered_cases_count"] == 1
