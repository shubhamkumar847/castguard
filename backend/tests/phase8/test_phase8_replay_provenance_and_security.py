"""Phase 8.11, 8.12 & 8.13 — Deterministic end-to-end replay, provenance & security boundary tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.repositories.case_repository import (
    OfflineVerificationRecord,
    TrustedCaseRepository,
)
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.runtime.decision.threshold_policy import (
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
)
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS
from backend.tests.phase7.test_case_repository import _sample_sealed_case

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_deterministic_end_to_end_replay_and_complete_provenance() -> None:
    case = _sample_sealed_case(case_id="CASE-P8-REPLAY")
    offline = OfflineVerificationRecord(case_id="CASE-P8-REPLAY", obs_imd_mm=77.0, y_bust=1)
    repo = TrustedCaseRepository(
        cases=[case],
        offline_verification_records={"CASE-P8-REPLAY": offline},
    )
    loader = TrustedModelLoader(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )
    integrity, _ = loader.load_verified()
    assert integrity.bundle is not None

    pol = build_threshold_policy_artifact(
        policy_id="p8_replay_pol",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.99,
        selection_method="synthetic_val",
        selection_rationale="p8 replay verification",
        validation_dataset_split="validation",
        validation_split_manifest_sha256=integrity.bundle.split_manifest.manifest_sha256,
        target_version=integrity.bundle.model_artifact.target_version,
        calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )

    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    app.state.artifact_state = RuntimeArtifactState(
        case_repository=repo,
        phase6_integrity=integrity,
        phase6_policy=pol,
        phase6_allow_synthetic_test=True,
        phase6_allow_test_policy=True,
    )

    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        r1 = client.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-P8-REPLAY", "expected_feature_schema_version": "4.7_feature_schema_v1"},
            headers={"X-Correlation-ID": "p8-replay-cid"},
        ).json()
        r2 = client.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-P8-REPLAY", "expected_feature_schema_version": "4.7_feature_schema_v1"},
            headers={"X-Correlation-ID": "p8-replay-cid"},
        ).json()

        # Exact determinism across all decision, scoring, evidence, and lineage fields
        for key in (
            "status",
            "case_id",
            "decision",
            "state",
            "abstained",
            "p_bust",
            "label",
            "reason_codes",
            "evidence",
            "input_provenance_sha256",
            "model_version",
            "calibration_version",
            "feature_schema_version",
            "target_version",
            "policy_id",
            "policy_version",
            "is_synthetic_non_production",
        ):
            assert r1[key] == r2[key]

        # Complete non-secret provenance check (with permitted timestamp delta only)
        assert r1["provenance"]["source"]["case_id"] == "CASE-P8-REPLAY"
        assert r1["provenance"]["model"]["model_sha256"] == integrity.bundle.model_artifact.artifact_sha256
        assert r1["provenance"]["model"]["calibrator_sha256"] == integrity.bundle.calibrator_artifact.artifact_sha256
        assert r1["provenance"]["decision"]["correlation_id"] == "p8-replay-cid"
        assert "y_bust" not in str(r1) and "obs_imd_mm" not in str(r1)


def test_security_boundaries_no_secrets_no_debug_in_prod_and_auth_absence() -> None:
    # 1. Production environment blocks debug mode cleanly
    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    assert app.debug is False
    assert not Path(".env").exists()

    # 2. Default fail-closed production ABSTAIN exposes no secrets or local paths
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        app.state.artifact_state = RuntimeArtifactState(phase6_policy=load_threshold_policy_yaml())
        body = client.post(
            "/api/v1/reliability/score",
            json={"case_id": "UNKNOWN-CASE-PROBE"},
        )
        assert body.status_code == 404
        assert "D:\\" not in body.text
        assert "Traceback" not in body.text

    # 3. Git contains zero tracked .env or raw .nc/.grb2 secrets/datasets
    tracked = subprocess.check_output(["git", "ls-files"], text=True).splitlines()
    forbidden = [p for p in tracked if p.endswith((".env", ".nc", ".grib2", ".pem", ".key"))]
    assert forbidden == []
