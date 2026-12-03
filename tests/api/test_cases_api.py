"""GET /api/v1/cases positive, negative, and repository-source verification."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from backend.app.core.config import Settings
from backend.app.repositories.case_repository import TrustedCaseRepository
from backend.app.services.reliability_service import RuntimeArtifactState
from backend.tests.phase7.test_case_repository import _sample_sealed_case
from tests.api.conftest import assert_no_sensitive_or_path_leak, assert_reliability_invariants


@pytest.mark.live
def test_live_cases_positive_contract_and_method_guard(live_client: httpx.Client) -> None:
    resp = live_client.get("/api/v1/cases")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert isinstance(body["cases"], list)
    assert body["count"] == len(body["cases"])
    assert body["source"] in ("default_synthetic_demo", "trusted_case_repository")
    if body["source"] == "default_synthetic_demo":
        assert "CASE-TEESTA-DEMO-001" in body["cases"]
    assert_no_sensitive_or_path_leak(body)

    bad_method = live_client.post("/api/v1/cases", json={})
    assert bad_method.status_code == 405
    assert bad_method.json()["code"] == "HTTP_405"


@pytest.mark.live
def test_live_score_default_teesta_demo_case_abstains_safely(live_client: httpx.Client) -> None:
    cases_body = live_client.get("/api/v1/cases").json()
    if "CASE-TEESTA-DEMO-001" not in cases_body.get("cases", []):
        pytest.skip("SKIPPED — CASE-TEESTA-DEMO-001 not active on configured repository")

    resp = live_client.post(
        "/api/v1/reliability/score",
        json={
            "case_id": "CASE-TEESTA-DEMO-001",
            "expected_feature_schema_version": "4.7_feature_schema_v1",
        },
        headers={"X-Correlation-ID": "api-test-teesta-demo"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_id"] == "CASE-TEESTA-DEMO-001"
    assert body["is_synthetic_non_production"] is True
    assert_reliability_invariants(body)
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.isolated
def test_isolated_cases_listing_repository_vs_default_demo(
    isolated_app_factory,
    tmp_path: Path,
) -> None:
    # 1. With registered repository -> returns sorted case IDs from repository
    repo = TrustedCaseRepository(
        cases=[
            _sample_sealed_case(case_id="CASE-REG-002"),
            _sample_sealed_case(case_id="CASE-REG-001"),
        ]
    )
    with isolated_app_factory(artifact_state=RuntimeArtifactState(case_repository=repo)) as client_reg:
        body = client_reg.get("/api/v1/cases").json()
        assert body == {
            "cases": ["CASE-REG-001", "CASE-REG-002"],
            "count": 2,
            "source": "trusted_case_repository",
        }

    # 2. When explicit manifest path is configured with empty repository -> does not expose demo fallback
    empty_manifest = tmp_path / "empty_cases.json"
    empty_manifest.write_text('{"cases": []}', encoding="utf-8")
    with isolated_app_factory(
        settings=Settings(environment="test", case_manifest_path=empty_manifest),
        artifact_state=RuntimeArtifactState(case_repository=TrustedCaseRepository()),
    ) as client_manifest:
        body_empty = client_manifest.get("/api/v1/cases").json()
        assert body_empty == {
            "cases": [],
            "count": 0,
            "source": "trusted_case_repository",
        }
