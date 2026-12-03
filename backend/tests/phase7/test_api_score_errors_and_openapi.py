"""Phase 7.10, 7.11 & 7.12 — Score endpoint, safe error mapping & OpenAPI contract tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.repositories.case_repository import TrustedCaseRepository
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.runtime.decision.decision_engine import TRUST_EXACT_LABEL
from backend.runtime.decision.threshold_policy import (
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
)
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS
from backend.tests.phase7.test_case_repository import _sample_sealed_case

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_score_endpoint_case_replay_error_statuses_and_correlation_id() -> None:
    case = _sample_sealed_case(case_id="CASE-API-001")
    out_of_scope_case = _sample_sealed_case(case_id="CASE-API-OOS", lead_day=12)
    repo = TrustedCaseRepository(cases=[case, out_of_scope_case])

    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    app.state.artifact_state = RuntimeArtifactState(
        case_repository=repo,
        phase6_policy=load_threshold_policy_yaml(),
    )

    with TestClient(app, raise_server_exceptions=False, headers=TEST_SCORER_HEADERS) as client:
        # 1. Valid known case while C4/artifacts missing -> 200 ABSTAIN cleanly
        r_abstain = client.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-API-001", "expected_feature_schema_version": "4.7_feature_schema_v1"},
            headers={"X-Correlation-ID": "trace-710-abstain"},
        )
        assert r_abstain.status_code == 200
        assert r_abstain.headers["X-Correlation-ID"] == "trace-710-abstain"
        b_abs = r_abstain.json()
        assert b_abs["status"] == "success"
        assert b_abs["case_id"] == "CASE-API-001"
        assert b_abs["state"] == "ABSTAIN" and b_abs["abstained"] is True and b_abs["p_bust"] is None
        assert "POLICY_NOT_APPROVED" in b_abs["reason_codes"]

        # 2. Out-of-scope known case (lead 12 > C2 cap) -> ABSTAIN with SCOPE_UNSUPPORTED_LEAD
        b_oos = client.post("/api/v1/reliability/score", json={"case_id": "CASE-API-OOS"}).json()
        assert b_oos["state"] == "ABSTAIN" and b_oos["abstained"] is True and b_oos["p_bust"] is None
        assert "SCOPE_UNSUPPORTED_LEAD" in b_oos["reason_codes"]

        # 3. Unknown case -> 404 CASE_NOT_FOUND
        r_404 = client.post("/api/v1/reliability/score", json={"case_id": "CASE-DOES-NOT-EXIST"})
        assert r_404.status_code == 404
        assert r_404.json()["code"] == "CASE_NOT_FOUND"

        # 4. Malformed JSON -> 400 MALFORMED_JSON
        r_400 = client.post(
            "/api/v1/reliability/score",
            content=b"{bad json",
            headers={"Content-Type": "application/json"},
        )
        assert r_400.status_code == 400
        assert r_400.json()["code"] == "MALFORMED_JSON"

        # 5. Schema validation error (traversal / missing case_id / extra label) -> 422 VALIDATION_ERROR
        r_422 = client.post("/api/v1/reliability/score", json={"case_id": "../secret"})
        assert r_422.status_code == 422
        assert r_422.json()["code"] == "VALIDATION_ERROR"

        # 6. Synthetic TRUST path over verified case replay + OpenAPI check
        loader = TrustedModelLoader(
            SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
        )
        integrity, _ = loader.load_verified()
        assert integrity.bundle is not None
        app.state.artifact_state = RuntimeArtifactState(
            case_repository=repo,
            phase6_integrity=integrity,
            phase6_policy=build_threshold_policy_artifact(
                policy_id="api_case_pol",
                approval_status="APPROVED",
                c4_approved_by_owner=False,
                is_synthetic_non_production=True,
                theta_caution=0.99,
                selection_method="val",
                selection_rationale="api replay test",
                validation_dataset_split="validation",
                target_version=integrity.bundle.model_artifact.target_version,
                calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
                uncertainty_notes="synthetic",
            ),
            phase6_allow_synthetic_test=True,
            phase6_allow_test_policy=True,
        )
        r_ok = client.post("/api/v1/reliability/score", json={"case_id": "CASE-API-001"})
        assert r_ok.status_code == 200
        b_ok = r_ok.json()
        assert b_ok["state"] == "TRUST"
        assert b_ok["label"] == TRUST_EXACT_LABEL
        assert b_ok["abstained"] is False and b_ok["p_bust"] is not None
        assert b_ok["provenance"]["source"]["case_id"] == "CASE-API-001"

        # 7. Repository init failure returns sanitized 503 CASE_REPOSITORY_UNAVAILABLE
        app.state.artifact_state = RuntimeArtifactState(
            case_repository_error="Simulated missing repo"
        )
        r_503 = client.post("/api/v1/reliability/score", json={"case_id": "CASE-API-001"})
        assert r_503.status_code == 503
        assert r_503.json()["code"] == "CASE_REPOSITORY_UNAVAILABLE"

        # 8. OpenAPI specification documents CaseReplayScoreRequest & status codes cleanly
        spec = client.get("/openapi.json").json()
        score_op = spec["paths"]["/api/v1/reliability/score"]["post"]
        for code in ("200", "400", "404", "422", "500", "503"):
            assert code in score_op["responses"]
        assert "CaseReplayScoreRequest" in spec["components"]["schemas"]
        assert "ReliabilityScoreResponse" in spec["components"]["schemas"]
