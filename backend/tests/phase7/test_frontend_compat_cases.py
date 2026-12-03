"""Compatibility tests for GET /api/v1/cases and default CASE-TEESTA-DEMO-001 replay."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.tests.auth_helpers import TEST_API_KEY_HASHES, TEST_SCORER_HEADERS


def test_cases_endpoint_and_default_teesta_demo_score() -> None:
    app = create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES))
    with TestClient(app, headers=TEST_SCORER_HEADERS) as client:
        cases_resp = client.get("/api/v1/cases")
        assert cases_resp.status_code == 200
        body = cases_resp.json()
        assert body["cases"] == ["CASE-TEESTA-DEMO-001"]
        assert body["source"] == "default_synthetic_demo"

        score_resp = client.post(
            "/api/v1/reliability/score",
            json={
                "case_id": "CASE-TEESTA-DEMO-001",
                "expected_feature_schema_version": "4.7_feature_schema_v1",
            },
        )
        assert score_resp.status_code == 200
        scored = score_resp.json()
        assert scored["case_id"] == "CASE-TEESTA-DEMO-001"
        assert scored["decision"] == "ABSTAIN"
        assert scored["state"] == "ABSTAIN"
        assert scored["abstained"] is True
        assert scored["p_bust"] is None
        assert scored["is_synthetic_non_production"] is True
        assert len(scored["input_provenance_sha256"]) == 64

        missing_resp = client.post(
            "/api/v1/reliability/score",
            json={"case_id": "CASE-DOES-NOT-EXIST"},
        )
        assert missing_resp.status_code == 404
        assert missing_resp.json()["code"] == "CASE_NOT_FOUND"
