"""Tests verifying Data V1/V2 + all 25 HydroBASINS ML locations + Backend integration."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient
import lightgbm as lgb
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.reliability import AreaErrorV21ScoreRequest
from backend.app.services.data_ml_service import _list_area_v2_subbasins, score_area_error_v21
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS
from tests.api.conftest import assert_no_sensitive_or_path_leak


def _sample_area_record(area_id: str = "hybas_l7_4070912240", forecast_mm: float = 12.0) -> dict:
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


def _build_25_exact_area_estimator():
    scripts_dir = str(Path(__file__).resolve().parents[3] / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import area_v2_features as feat
    import infer_exploratory_area_v2 as infer_v2
    import train_exploratory_area_v2_1 as trainer_v21

    subbasins = _list_area_v2_subbasins()
    assert len(subbasins) == 25
    area_ids = [s["area_id"] for s in subbasins]
    area_to_code = {aid: i for i, aid in enumerate(area_ids)}
    area_metadata = {}
    for i, s in enumerate(subbasins):
        area_metadata[s["area_id"]] = {
            "area_id": s["area_id"],
            "hybas_id": s["hybas_id"],
            "hydrobasins_level": s["hydrobasins_level"],
            "region_group": s["region_group"],
            "area_label": s["area_label"],
            "polygon_area_km2": 10000.0 + i * 450.0,
            "imd_valid_cells": 16 + (i % 10),
            "imd_valid_fraction": 0.90,
            "centroid_lat": 22.0 + (i // 5) * 1.4,
            "centroid_lon": 85.0 + (i % 5) * 2.3,
        }
    neighbor_graph = feat.compute_neighbor_graph(area_metadata, k=4)
    rng = np.random.default_rng(42)

    rows = []
    y_list = []
    for day in range(12):
        vd = f"2018-07-{day + 1:02d}"
        for idx, aid in enumerate(area_ids):
            fc = float(rng.uniform(0.5, 45.0))
            rec = _sample_area_record(aid, forecast_mm=fc)
            rec["valid_date_imd"] = vd
            rows.append(rec)
            y_list.append(max(0.0, 0.5 + 0.55 * fc + float(rng.normal(0.0, 2.5))))

    X = feat.build_v2_1_feature_matrix(rows, area_metadata, area_to_code, neighbor_graph)
    y = np.asarray(y_list, dtype=np.float64)

    lgb_wrap = feat.make_nonnegative_regressor(
        lgb.LGBMRegressor(
            objective="regression_l1", n_estimators=10, num_leaves=8, max_depth=3, random_state=0, verbose=-1
        )
    )
    lgb_wrap.fit(X, y, categorical_feature=[feat.AREA_CODE_FEATURE_INDEX])

    hgb_wrap = feat.make_nonnegative_regressor(
        HistGradientBoostingRegressor(
            loss="absolute_error",
            max_iter=10,
            max_leaf_nodes=8,
            max_depth=3,
            categorical_features=[feat.AREA_CODE_FEATURE_INDEX],
            random_state=0,
        )
    )
    hgb_wrap.fit(X, y)

    cqr_80 = trainer_v21.fit_and_calibrate_cqr(X[:200], y[:200], X[200:], y[200:], 0.20, 0.10, 0.90, seed=1)
    cqr_90 = trainer_v21.fit_and_calibrate_cqr(X[:200], y[:200], X[200:], y[200:], 0.10, 0.05, 0.95, seed=2)

    per_area_bounds = {
        aid: {
            "forecast_mm_train_max": 50.0,
            "forecast_mm_train_p999": 48.0,
            "fcst_cell_max_mm_train_max": 90.0,
        }
        for aid in area_ids
    }
    artifact = {
        "model_version": "exploratory_lgbm_area_abs_error_v2_1",
        "dataset_sha256": "syn_25_areas",
        "manifest_sha256": "syn_25_manifest",
        "area_ids": area_ids,
        "area_to_code": area_to_code,
        "area_metadata": area_metadata,
        "neighbor_graph": neighbor_graph,
        "point_estimators": {
            "lgbm_seeds": [lgb_wrap],
            "hgb": hgb_wrap,
            "weights": {"lgbm_mean": 0.5, "hgb": 0.5},
        },
        "cqr": {"80": cqr_80, "90": cqr_90},
        "training_only_ood_bounds": {
            "computed_on_split": "train_2010_2016_only",
            "global_forecast_mm_train_max": 100.0,
            "global_fcst_cell_max_mm_train_max": 200.0,
            "per_area_bounds": per_area_bounds,
        },
    }
    records = {aid: _sample_area_record(aid, forecast_mm=10.0 + (i % 5) * 3.0) for i, aid in enumerate(area_ids)}
    return infer_v2.AreaErrorEstimatorV21(artifact), records


def test_data_ml_status_reports_all_25_subbasins_and_verified_synthetic_bundle() -> None:
    with TestClient(
        create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES)),
        headers=TEST_SCORER_HEADERS,
    ) as client:
        resp = client.get("/api/v1/metadata/data-ml-status")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "connected"
        assert body["governance"]["production_p_bust_mode"] == "FAIL_CLOSED_ABSTAIN"
        assert body["data_layer"]["included_clean_cases"] == 1220
        assert body["data_layer"]["area_v2_scripts_present"] is True
        assert body["data_layer"]["area_v2_subbasin_count"] == 25
        subbasins = body["data_layer"]["area_v2_subbasins"]
        assert len(subbasins) == 25
        assert subbasins[0]["area_id"] == "hybas_l7_4070912240"
        assert body["exploratory_ml_v1"]["test_lgbm_mae_mm"] == 9.6361
        assert body["exploratory_ml_v1"]["integrated_into_synthetic_api"] is False
        assert body["phase5_synthetic_ml"]["bundle_verified"] is True
        assert body["phase5_synthetic_ml"]["model_version"] == "5.4_lightgbm_trainer_v1"
        assert body["exploratory_ml_v2_1"]["emits_p_bust"] is False
        assert_no_sensitive_or_path_leak(body)


def test_area_v21_endpoint_all_25_subbasins_handles_present_and_absent_pickle(monkeypatch, tmp_path: Path) -> None:
    from backend.app.services import data_ml_service

    subbasins = _list_area_v2_subbasins()
    assert len(subbasins) == 25
    all_25_records = {
        sb["area_id"]: _sample_area_record(sb["area_id"], forecast_mm=42.39)
        for sb in subbasins
    }

    with TestClient(
        create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES)),
        headers=TEST_SCORER_HEADERS,
    ) as client:
        # 1. Verify fail-closed ABSTAIN path when local .pkl is absent
        monkeypatch.setattr(data_ml_service, "AREA_V21_MODEL_REL", "model_artifacts/does_not_exist_test.pkl")
        resp_missing = client.post(
            "/api/v1/ml/area-error-v21",
            json={"records_by_area": all_25_records},
        )
        assert resp_missing.status_code == 200
        b_missing = resp_missing.json()
        assert b_missing["snapshot_status"] == "ABSTAIN"
        assert "LOCAL_MODEL_ARTIFACT_NOT_PRESENT" in b_missing["snapshot_reason_codes"]
        assert b_missing["p_bust"] is None
        assert len(b_missing["predictions"]) == 25
        for sb in subbasins:
            assert b_missing["predictions"][sb["area_id"]]["status"] == "ABSTAIN"
            assert b_missing["predictions"][sb["area_id"]]["p_bust"] is None
        assert_no_sensitive_or_path_leak(b_missing)

        # 2. If real local v2.1 pickle exists on disk, verify live 25/25 OK scoring through HTTP
        monkeypatch.undo()
        real_pkl = data_ml_service.REPO_ROOT / data_ml_service.AREA_V21_MODEL_REL
        if real_pkl.is_file():
            resp_live = client.post(
                "/api/v1/ml/area-error-v21",
                json={"records_by_area": all_25_records},
            )
            assert resp_live.status_code == 200
            b_live = resp_live.json()
            assert b_live["snapshot_status"] == "OK"
            assert b_live["p_bust"] is None
            assert b_live["metadata"]["model_artifact_present"] is True
            assert len(b_live["predictions"]) == 25
            for sb in subbasins:
                pred = b_live["predictions"][sb["area_id"]]
                assert pred["status"] == "OK"
                assert pred["estimated_abs_error_mm"] >= 0.0
                assert pred["p_bust"] is None

        # 3. Leakage guard rejects forbidden observation keys with HTTP 422
        bad_25 = dict(all_25_records)
        bad_rec = dict(bad_25["hybas_l7_4070912240"])
        bad_rec["observed_mm"] = 45.0
        bad_25["hybas_l7_4070912240"] = bad_rec
        leak_resp = client.post(
            "/api/v1/ml/area-error-v21",
            json={"records_by_area": bad_25},
        )
        assert leak_resp.status_code == 422
        assert leak_resp.json()["code"] == "VALIDATION_ERROR"


def test_area_v21_service_scores_all_25_exact_hydrobasins_locations_when_model_loaded() -> None:
    estimator, records = _build_25_exact_area_estimator()
    req = AreaErrorV21ScoreRequest(records_by_area=records)
    scored = score_area_error_v21(req, estimator=estimator)
    assert scored["snapshot_status"] == "OK"
    assert scored["p_bust"] is None
    assert scored["metadata"]["model_artifact_present"] is True
    assert len(scored["predictions"]) == 25
    for area_id, pred in scored["predictions"].items():
        assert area_id.startswith("hybas_l")
        assert pred["status"] == "OK"
        assert pred["estimated_abs_error_mm"] >= 0.0
        assert len(pred["conformal_80_interval_mm"]) == 2
        assert len(pred["conformal_90_interval_mm"]) == 2
        assert pred["p_bust"] is None


def test_phase5_synthetic_preview_scores_all_5_basin_regions_while_production_abstains() -> None:
    region_coords = [
        ("Teesta_L7", 27.0, 88.5),
        ("Brahmaputra", 27.25, 94.75),
        ("Barak_Meghna", 24.75, 92.75),
        ("Lower_Ganga", 25.5, 85.25),
        ("Eastern_Plateau_Coastal", 22.75, 86.25),
    ]
    with TestClient(
        create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES)),
        headers=TEST_SCORER_HEADERS,
    ) as client:
        for _, lat, lon in region_coords:
            payload = {
                "product": "GEFSv12_reforecast",
                "issue_time_utc": "2019-07-10T00:00:00Z",
                "lead_day": 1,
                "lat": lat,
                "lon": lon,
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
            prod_resp = client.post("/api/v1/reliability/score", json=payload)
            assert prod_resp.status_code == 200
            assert prod_resp.json()["state"] == "ABSTAIN"
            assert prod_resp.json()["p_bust"] is None

            synth_resp = client.post("/api/v1/ml/synthetic-preview", json=payload)
            assert synth_resp.status_code == 200
            synth_body = synth_resp.json()
            assert synth_body["is_synthetic_non_production"] is True
            assert synth_body["state"] in ("TRUST", "CAUTION")
            assert synth_body["abstained"] is False
            assert isinstance(synth_body["p_bust"], float)
            assert 0.0 <= synth_body["p_bust"] <= 1.0
            assert synth_body["model_version"] == "5.4_lightgbm_trainer_v1"
            assert_no_sensitive_or_path_leak(synth_body)
