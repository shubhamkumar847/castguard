"""FastAPI API contract, fail-closed ABSTAIN, OpenAPI & artifact scoring tests for Stage 3.10."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.pipelines.calibration import APPROVED_TRUST_WORDING, CalibrationAndOodEngine, CalibrationConfig, save_calibration_artifact
from backend.pipelines.training import ModelTrainingConfig, ModelTrainingPipeline, save_model_artifact
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS
from backend.tests.phase3.test_training_and_calibration import _build_synthetic_samples


def _valid_score_payload(*, max_spike_mm: float | None = None) -> dict:
    return {
        "product": "GEFSv12_reforecast",
        "issue_time_utc": "2019-07-08T00:00:00Z",
        "lead_day": 3,
        "lat": 20.0,
        "lon": 78.0,
        "feature_available_utc": "2019-07-08T00:00:00Z",
        "member_precip_mm": {
            "c00": 12.0,
            "p01": 10.5,
            "p02": 14.0 if max_spike_mm is None else max_spike_mm,
            "p03": 11.2,
            "p04": 13.1,
        },
    }


def test_runtime_endpoints_default_fail_closed_abstain_and_openapi() -> None:
    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        # Existing Phase 1 health endpoint remains 200 OK
        assert client.get("/api/v1/health").status_code == 200

        # OpenAPI includes new Stage 3.10 endpoints
        openapi_paths = client.get("/openapi.json").json()["paths"]
        assert "/api/v1/reliability/score" in openapi_paths
        assert "/api/v1/reliability/readiness" in openapi_paths
        assert "/api/v1/metadata/contract" in openapi_paths

        # Readiness honestly reflects fail-closed ABSTAIN while C4/C5 open & no artifacts loaded
        rd = client.get("/api/v1/reliability/readiness")
        assert rd.status_code == 200
        rd_data = rd.json()
        assert rd_data["ready_for_calibrated_scoring"] is False
        assert rd_data["fallback_mode"] == "FAIL_CLOSED_ABSTAIN"

        # Contract metadata exposes approved C1-C3 & TRUST wording
        meta = client.get("/api/v1/metadata/contract")
        assert meta.status_code == 200
        assert meta.json()["approved_trust_wording"] == APPROVED_TRUST_WORDING

        # Scoring defaults safely to ABSTAIN with p_bust=None and calibrated=False
        resp = client.post("/api/v1/reliability/score", json=_valid_score_payload())
        assert resp.status_code == 200
        body = resp.json()
        assert body["decision"] == "ABSTAIN"
        assert body["p_bust"] is None
        assert body["calibrated"] is False
        assert "NOT a flood warning" in body["safety_notice"]


def test_runtime_scoring_rejects_invalid_causality_scope_and_extra_fields() -> None:
    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        # 1. Extra forbidden field (observation leakage attempt) -> 422
        bad_obs = _valid_score_payload()
        bad_obs["obs_imd_mm"] = 120.0
        assert client.post("/api/v1/reliability/score", json=bad_obs).status_code == 422

        # 2. Non-causal future feature timestamp -> 422
        bad_ts = _valid_score_payload()
        bad_ts["feature_available_utc"] = "2019-07-08T06:00:00Z"
        assert client.post("/api/v1/reliability/score", json=bad_ts).status_code == 422

        # 3. Lead Day 10 (> C2 cap 9) -> 422
        bad_lead = _valid_score_payload()
        bad_lead["lead_day"] = 10
        assert client.post("/api/v1/reliability/score", json=bad_lead).status_code == 422

        # 4. Off-grid coordinate (not 0.25-deg lattice) -> 422
        bad_lat = _valid_score_payload()
        bad_lat["lat"] = 20.13
        assert client.post("/api/v1/reliability/score", json=bad_lat).status_code == 422

        # 5. Non-00Z cycle -> 422
        bad_cycle = _valid_score_payload()
        bad_cycle["issue_time_utc"] = "2019-07-08T12:00:00Z"
        bad_cycle["feature_available_utc"] = "2019-07-08T12:00:00Z"
        assert client.post("/api/v1/reliability/score", json=bad_cycle).status_code == 422


def test_runtime_scoring_with_loaded_verified_artifacts_and_corrupt_fallback(tmp_path: Path) -> None:
    samples = _build_synthetic_samples(n_init_dates=28, day_step=3)
    model_art, _, cal_s = ModelTrainingPipeline().train_and_evaluate(
        samples, ModelTrainingConfig(is_synthetic_non_production=True, n_estimators=25)
    )
    cal_bundle = CalibrationAndOodEngine().fit_and_evaluate(
        model_art, cal_s, CalibrationConfig(is_synthetic_non_production=True, theta_caution=0.94)
    )

    m_path = tmp_path / "model.json"
    c_path = tmp_path / "cal.json"
    save_model_artifact(model_art, m_path)
    save_calibration_artifact(cal_bundle, c_path)

    # Configured paths load cleanly, though C4/C5 open gates still hold production back unless test flag enabled
    app = create_app(
        Settings(
            environment="test",
            api_key_hashes=TEST_API_KEY_HASHES,
            model_artifact_path=m_path,
            calibration_artifact_path=c_path,
            c4_approved=False,
            c5_approved=False,
        )
    )
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        # Even with paths loaded, C4/C5=False enforces fail-closed ABSTAIN
        r_blocked = client.post("/api/v1/reliability/score", json=_valid_score_payload()).json()
        assert r_blocked["decision"] == "ABSTAIN"

        # Simulate verified approved scoring state in test app
        app.state.artifact_state = RuntimeArtifactState(
            model=model_art,
            calibration=cal_bundle,
            allow_unapproved_test_bundle=True,
        )
        r_trust = client.post("/api/v1/reliability/score", json=_valid_score_payload()).json()
        assert r_trust["decision"] in ("TRUST", "CAUTION")
        if r_trust["decision"] == "TRUST":
            assert r_trust["decision_label"] == APPROVED_TRUST_WORDING

        # OOD spike forces ABSTAIN even when artifact is loaded
        r_ood = client.post("/api/v1/reliability/score", json=_valid_score_payload(max_spike_mm=9999.0)).json()
        assert r_ood["decision"] == "ABSTAIN"
        assert r_ood["ood_detected"] is True

    # Tampered model artifact on disk fails startup verification safely to ABSTAIN
    m_path.write_text('{"corrupt": true}', encoding="utf-8")
    app_bad = create_app(
        Settings(
            environment="test",
            api_key_hashes=TEST_API_KEY_HASHES,
            model_artifact_path=m_path,
            calibration_artifact_path=c_path,
            c4_approved=True,
            c5_approved=True,
        )
    )
    with TestClient(app_bad, headers=TEST_SCORER_HEADERS) as client_bad:
        r_err = client_bad.post("/api/v1/reliability/score", json=_valid_score_payload()).json()
        assert r_err["decision"] == "ABSTAIN"
        assert "Artifact verification failed" in r_err["abstain_reason"]
