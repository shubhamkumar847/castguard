"""Phase 7.9 — Health liveness vs component readiness tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.repositories.case_repository import TrustedCaseRepository
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.runtime.decision.threshold_policy import build_threshold_policy_artifact
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS
from backend.tests.phase7.test_case_repository import _sample_sealed_case

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_liveness_and_component_readiness_without_paths_or_secrets(tmp_path: Path) -> None:
    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        # Liveness succeeds independently of scientific artifacts
        h = client.get("/api/v1/health")
        assert h.status_code == 200
        assert h.json()["status"] == "healthy"

        # Default readiness honestly reports not_ready while C4/C5 open & artifacts missing
        rd = client.get("/api/v1/reliability/readiness")
        assert rd.status_code == 200
        body = rd.json()
        assert body["status"] == "not_ready"
        assert body["api"] == "healthy"
        assert body["case_repository"] == "healthy"
        assert body["model"] == "unavailable"
        assert body["calibrator"] == "unavailable"
        assert body["threshold_policy"] == "not_approved"
        assert body["scoring_ready"] is False
        assert str(tmp_path) not in str(body)

        # Simulate full synthetic test readiness in app state
        loader = TrustedModelLoader(
            SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
        )
        integrity, _ = loader.load_verified()
        assert integrity.bundle is not None
        app.state.artifact_state = RuntimeArtifactState(
            phase6_integrity=integrity,
            phase6_policy=build_threshold_policy_artifact(
                policy_id="rd_pol",
                approval_status="APPROVED",
                c4_approved_by_owner=False,
                is_synthetic_non_production=True,
                theta_caution=0.5,
                selection_method="val",
                selection_rationale="rd test",
                validation_dataset_split="validation",
                target_version=integrity.bundle.model_artifact.target_version,
                calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
                uncertainty_notes="synthetic",
            ),
            phase6_allow_synthetic_test=True,
            phase6_allow_test_policy=True,
            case_repository=TrustedCaseRepository(cases=[_sample_sealed_case()]),
        )
        rd_ok = client.get("/api/v1/reliability/readiness").json()
        assert rd_ok["status"] == "ready"
        assert rd_ok["scoring_ready"] is True
        assert rd_ok["model"] == "ready"
        assert rd_ok["calibrator"] == "ready"
        assert rd_ok["threshold_policy"] == "approved"
        assert rd_ok["registered_cases_count"] == 1

    # Corrupt case manifest path on startup -> case_repository reports unavailable cleanly (zero paths leaked)
    bad_manifest = tmp_path / "missing_cases.json"
    app_bad = create_app(
        Settings(
            environment="test",
            api_key_hashes=TEST_API_KEY_HASHES,
            case_manifest_path=bad_manifest,
        )
    )
    with TestClient(app_bad, headers=TEST_SCORER_HEADERS) as client_bad:
        rd_bad = client_bad.get("/api/v1/reliability/readiness").json()
        assert rd_bad["case_repository"] == "unavailable"
        assert rd_bad["scoring_ready"] is False
        assert str(tmp_path) not in rd_bad["reason"]
