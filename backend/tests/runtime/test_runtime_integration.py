"""Phase 6.12 — End-to-End Runtime Engine & FastAPI Safety Integration Tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.runtime.decision.decision_engine import TRUST_EXACT_LABEL
from backend.runtime.decision.threshold_policy import (
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
)
from backend.runtime.engine import RuntimeReliabilityEngine
from backend.runtime.safeguards.artifact_integrity import load_and_verify_runtime_bundle
from backend.tests.runtime.test_input_quality import _valid_raw_payload

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_end_to_end_runtime_engine_fail_closed_and_synthetic_scoring_paths() -> None:
    integrity_ok = load_and_verify_runtime_bundle(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )
    assert integrity_ok.valid is True and integrity_ok.bundle is not None
    default_proposed = load_threshold_policy_yaml()

    # 1. Production mode with default PROPOSED policy & synthetic artifact -> ABSTAIN cleanly
    r_prod = RuntimeReliabilityEngine.evaluate(
        _valid_raw_payload(),
        integrity_outcome=load_and_verify_runtime_bundle(SYNTH_BUNDLE_DIR, runtime_mode="production"),
        policy=default_proposed,
        runtime_mode="production",
    )
    assert r_prod.state == "ABSTAIN" and r_prod.abstained is True and r_prod.p_bust is None
    assert "ARTIFACT_SYNTHETIC_IN_PROD" in r_prod.reason_codes
    assert "POLICY_NOT_APPROVED" in r_prod.reason_codes

    # 2. Synthetic mode WITH approved test policy produces calibrated TRUST or CAUTION with full evidence
    test_policy_trust = build_threshold_policy_artifact(
        policy_id="synth_pol_high_cutoff",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.99,
        selection_method="synthetic_val",
        selection_rationale="software test path only",
        validation_dataset_split="validation",
        validation_split_manifest_sha256=integrity_ok.bundle.split_manifest.manifest_sha256,
        target_version=integrity_ok.bundle.model_artifact.target_version,
        calibration_version=integrity_ok.bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )
    r_trust = RuntimeReliabilityEngine.evaluate(
        _valid_raw_payload(),
        integrity_outcome=integrity_ok,
        policy=test_policy_trust,
        runtime_mode="synthetic_test",
        allow_synthetic_test_policy=True,
    )
    assert r_trust.state == "TRUST" and r_trust.abstained is False
    assert r_trust.label == TRUST_EXACT_LABEL
    assert r_trust.p_bust is not None and 0.0 <= r_trust.p_bust < 0.99
    assert r_trust.is_synthetic_non_production is True
    assert len(r_trust.evidence) >= 6

    # 3. Synthetic CAUTION path (high-spread forecast input + synthetic test policy)
    high_spread = _valid_raw_payload()
    high_spread["lead_day"] = 8
    del high_spread["valid_window_start_utc"]
    del high_spread["valid_window_end_utc"]
    high_spread["member_precip_mm"] = {
        "c00": 25.0,
        "p01": 5.0,
        "p02": 48.0,
        "p03": 12.0,
        "p04": 55.0,
    }
    test_policy_caution = build_threshold_policy_artifact(
        policy_id="synth_pol_mid_cutoff",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.50,
        selection_method="synthetic_val",
        selection_rationale="software test path only",
        validation_dataset_split="validation",
        validation_split_manifest_sha256=integrity_ok.bundle.split_manifest.manifest_sha256,
        target_version=integrity_ok.bundle.model_artifact.target_version,
        calibration_version=integrity_ok.bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )
    r_caution = RuntimeReliabilityEngine.evaluate(
        high_spread,
        integrity_outcome=integrity_ok,
        policy=test_policy_caution,
        runtime_mode="synthetic_test",
        allow_synthetic_test_policy=True,
    )
    assert r_caution.state == "CAUTION" and r_caution.abstained is False
    assert r_caution.p_bust is not None and r_caution.p_bust >= 0.50
    assert "DECISION_ELEVATED_BUST_SIGNAL" in r_caution.reason_codes

    # 4. Model exception inside evaluate() terminates cleanly as ABSTAIN without crash
    def _boom(_art, _recs):
        raise RuntimeError("injected error")

    r_err = RuntimeReliabilityEngine.evaluate(
        _valid_raw_payload(),
        integrity_outcome=integrity_ok,
        policy=test_policy_trust,
        runtime_mode="synthetic_test",
        allow_synthetic_test_policy=True,
        predictor_fn=_boom,
    )
    assert r_err.state == "ABSTAIN" and r_err.abstained is True and r_err.p_bust is None
    assert "MODEL_EXECUTION_ERROR" in r_err.reason_codes


def test_fastapi_endpoint_serves_phase6_fail_closed_and_synthetic_bundle_path() -> None:
    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    api_payload = {
        "product": "GEFSv12_reforecast",
        "issue_time_utc": "2019-07-08T00:00:00Z",
        "lead_day": 3,
        "lat": 20.0,
        "lon": 78.0,
        "feature_available_utc": "2019-07-08T00:00:00Z",
        "member_precip_mm": {"c00": 12.0, "p01": 10.5, "p02": 14.0, "p03": 11.2, "p04": 13.1},
    }
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        # Default fail-closed ABSTAIN carries Phase 6 fields alongside Phase 3 contract
        resp = client.post("/api/v1/reliability/score", json=api_payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["decision"] == "ABSTAIN"
        assert body["state"] == "ABSTAIN"
        assert body["abstained"] is True
        assert body["p_bust"] is None
        assert len(body["reason_codes"]) >= 1
        assert body["feature_schema_version"] == "4.7_feature_schema_v1"

        # Test-mode Phase 5 bundle + synthetic policy attached via app.state
        integrity = load_and_verify_runtime_bundle(
            SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
        )
        assert integrity.bundle is not None
        app.state.artifact_state = RuntimeArtifactState(
            phase6_integrity=integrity,
            phase6_policy=build_threshold_policy_artifact(
                policy_id="api_synth_pol",
                approval_status="APPROVED",
                c4_approved_by_owner=False,
                is_synthetic_non_production=True,
                theta_caution=0.99,
                selection_method="synthetic_val",
                selection_rationale="api test",
                validation_dataset_split="validation",
                target_version=integrity.bundle.model_artifact.target_version,
                calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
                uncertainty_notes="synthetic",
            ),
            phase6_allow_synthetic_test=True,
            phase6_allow_test_policy=True,
        )
        r_ok = client.post("/api/v1/reliability/score", json=api_payload).json()
        assert r_ok["state"] == "TRUST"
        assert r_ok["label"] == TRUST_EXACT_LABEL
        assert r_ok["decision_label"] == TRUST_EXACT_LABEL
        assert r_ok["abstained"] is False
        assert r_ok["p_bust"] is not None
        assert r_ok["is_synthetic_non_production"] is True
