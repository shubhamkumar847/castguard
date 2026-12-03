"""Tests verifying Data V1/V2 + Exploratory ML + Phase 5 Synthetic ML <-> Backend integration."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.reliability import AreaErrorV21ScoreRequest
from backend.app.services.data_ml_service import score_area_error_v21
from tests.api.conftest import assert_no_sensitive_or_path_leak


def _sample_area_record(area_id: str = "hybas_syn_00", forecast_mm: float = 12.0) -> dict:
    f36 = round(forecast_mm * 0.10, 6)
    f612 = round(forecast_mm * 0.25, 6)
    f1218 = round(forecast_mm * 0.30, 6)
    f1824 = round(forecast_mm * 0.25, 6)
    f2427 = round(forecast_mm - (f36 + f612 + f1218 + f1824), 6)
    return {
        "area_id": area_id,
        "valid_month": 7,
        "valid_day_of_year": 191,
        "forecast_mm": forecast_mm,
        "fcst_0_3h_mm": round(forecast_mm * 0.08, 6),
        "fcst_3_6h_mm": f36,
        "fcst_6_12h_mm": f612,
        "fcst_12_18h_mm": f1218,
        "fcst_18_24h_mm": f1824,
        "fcst_24_27h_mm": f2427,
        "fcst_cell_max_mm": round(forecast_mm * 1.4 + 0.5, 6),
        "fcst_cell_std_mm": round(forecast_mm * 0.25, 6),
    }


def test_data_ml_status_reports_real_reports_and_verified_synthetic_bundle() -> None:
    with TestClient(create_app(Settings(environment="test"))) as client:
        resp = client.get("/api/v1/metadata/data-ml-status")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "connected"
        assert body["governance"]["production_p_bust_mode"] == "FAIL_CLOSED_ABSTAIN"
        assert body["data_layer"]["included_clean_cases"] == 1220
        assert body["data_layer"]["area_v2_scripts_present"] is True
        assert body["exploratory_ml_v1"]["test_lgbm_mae_mm"] == 9.6361
        assert body["exploratory_ml_v1"]["integrated_into_synthetic_api"] is False
        assert body["phase5_synthetic_ml"]["bundle_verified"] is True
        assert body["phase5_synthetic_ml"]["model_version"] == "5.4_lightgbm_trainer_v1"
        assert body["exploratory_ml_v2_1"]["emits_p_bust"] is False
        assert_no_sensitive_or_path_leak(body)


def test_area_v21_endpoint_fails_closed_when_pickle_absent_and_blocks_leakage() -> None:
    with TestClient(create_app(Settings(environment="test"))) as client:
        resp = client.post(
            "/api/v1/ml/area-error-v21",
            json={"records_by_area": {"hybas_syn_00": _sample_area_record()}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["snapshot_status"] == "ABSTAIN"
        assert "LOCAL_MODEL_ARTIFACT_NOT_PRESENT" in body["snapshot_reason_codes"]
        assert body["p_bust"] is None
        assert_no_sensitive_or_path_leak(body)

        bad_rec = _sample_area_record()
        bad_rec["observed_mm"] = 45.0
        leak_resp = client.post(
            "/api/v1/ml/area-error-v21",
            json={"records_by_area": {"hybas_syn_00": bad_rec}},
        )
        assert leak_resp.status_code == 422
        assert leak_resp.json()["code"] == "VALIDATION_ERROR"


def test_area_v21_service_executes_estimator_when_provided() -> None:
    tests_dir = str(Path(__file__).resolve().parents[3] / "tests")
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    from test_infer_exploratory_area_v2_unittest import _make_synthetic_estimator

    estimator, records = _make_synthetic_estimator()
    req = AreaErrorV21ScoreRequest(records_by_area=records)
    scored = score_area_error_v21(req, estimator=estimator)
    assert scored["snapshot_status"] == "OK"
    assert scored["p_bust"] is None
    assert scored["metadata"]["model_artifact_present"] is True
    assert len(scored["predictions"]) == 25
    first_pred = next(iter(scored["predictions"].values()))
    assert first_pred["status"] == "OK"
    assert first_pred["estimated_abs_error_mm"] >= 0.0
    assert first_pred["p_bust"] is None


def test_phase5_synthetic_preview_scores_lgbm_while_production_score_abstains() -> None:
    inline_payload = {
        "product": "GEFSv12_reforecast",
        "issue_time_utc": "2019-07-10T00:00:00Z",
        "lead_day": 1,
        "lat": 26.5,
        "lon": 88.75,
        "feature_available_utc": "2019-07-10T00:00:00Z",
        "member_precip_mm": {
            "c00": 42.39,
            "p01": 38.1,
            "p02": 47.2,
            "p03": 40.5,
            "p04": 44.0,
        },
        "extra_metadata_keys": [],
    }
    with TestClient(create_app(Settings(environment="test"))) as client:
        prod_resp = client.post("/api/v1/reliability/score", json=inline_payload)
        assert prod_resp.status_code == 200
        assert prod_resp.json()["state"] == "ABSTAIN"
        assert prod_resp.json()["p_bust"] is None

        synth_resp = client.post("/api/v1/ml/synthetic-preview", json=inline_payload)
        assert synth_resp.status_code == 200
        synth_body = synth_resp.json()
        assert synth_body["is_synthetic_non_production"] is True
        assert synth_body["state"] in ("TRUST", "CAUTION")
        assert synth_body["abstained"] is False
        assert isinstance(synth_body["p_bust"], float)
        assert 0.0 <= synth_body["p_bust"] <= 1.0
        assert synth_body["model_version"] == "5.4_lightgbm_trainer_v1"
        assert_no_sensitive_or_path_leak(synth_body)
