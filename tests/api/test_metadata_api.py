"""Test 3 — GET /api/v1/metadata/contract governance & Brain C1–C5 verification."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from tests.api.conftest import APPROVED_C1_MEMBERS, assert_no_sensitive_or_path_leak


@pytest.mark.live
def test_live_metadata_contract_c1_c2_c3_and_open_gates(live_client: httpx.Client) -> None:
    resp = live_client.get("/api/v1/metadata/contract")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")
    body = resp.json()

    assert body["service"] == "CASTGUARD"
    assert "not a flood warning" in body["safety_notice"].lower()

    # C1 Option A
    c1 = body["approved_c1"]
    assert c1["status"] == "APPROVED_BY_PROJECT_OWNER"
    assert c1["option"] == "OPTION_A"
    assert c1["product"] == "GEFSv12_reforecast"
    assert c1["years"] == [2000, 2019]
    assert c1["cycle_utc"] == 0
    assert tuple(c1["members"]) == APPROVED_C1_MEMBERS

    # C2 Option A
    c2 = body["approved_c2"]
    assert c2["status"] == "APPROVED_BY_PROJECT_OWNER"
    assert c2["option"] == "OPTION_A"
    assert c2["lead_days"] == [1, 9]
    assert "03:00-03:00 utc lossless" in c2["temporal_matching"].lower()

    # C3 Option A (4,964 approved mainland cells, NEVER 129*135 = 17,415)
    c3 = body["approved_c3"]
    assert c3["status"] == "APPROVED_BY_PROJECT_OWNER"
    assert c3["option"] == "OPTION_A"
    assert c3["domain"] == "indian_mainland"
    assert c3["resolution_deg"] == 0.25
    assert c3["reference_valid_cells"] == 4964
    assert c3["reference_valid_cells"] != 129 * 135

    # C4, C5, AUD-013 must accurately report OPEN / UNRESOLVED
    gates = body["open_gates"]
    assert gates["C4"] == "OPEN"
    assert gates["C5"] == "OPEN"
    assert gates["AUD-013"] == "UNRESOLVED"

    # Cross-verify against readiness endpoint so governance signals never contradict
    readiness = live_client.get("/api/v1/reliability/readiness").json()
    assert readiness["c4_approved"] is False
    assert readiness["c5_approved"] is False
    assert_no_sensitive_or_path_leak(body)


@pytest.mark.isolated
def test_isolated_metadata_matches_authoritative_brain_documents() -> None:
    import json
    from fastapi.testclient import TestClient

    from backend.app.core.config import Settings
    from backend.app.main import create_app
    from tests.api.conftest import TEST_API_KEY_HASHES, TEST_READER_HEADERS

    ext_brain = Path("Brain/00_MASTER_INDEX/backend_brain.md")
    repo_brain = Path(".brain/.ORG_research/attachments/backend_brain.md")
    project_brain = json.loads(Path(".brain/PROJECT.brain.json").read_text(encoding="utf-8"))

    if ext_brain.is_file():
        brain_doc = ext_brain.read_text(encoding="utf-8")
        assert "OPTION_A" in brain_doc or "Option A" in brain_doc
        assert "4,964" in brain_doc
        assert "03Z–03Z" in brain_doc or "03:00" in brain_doc
    else:
        brain_doc = repo_brain.read_text(encoding="utf-8")
        assert project_brain.get("overall_status") == "FOUNDATION READY / MODEL NOT VERIFIED"

    assert "No elevated bust signal" in brain_doc

    with TestClient(
        create_app(Settings(environment="test", api_key_hashes=TEST_API_KEY_HASHES)),
        headers=TEST_READER_HEADERS,
    ) as client:
        meta = client.get("/api/v1/metadata/contract").json()
        assert meta["approved_c3"]["reference_valid_cells"] == 4964
        assert meta["approved_trust_wording"] in brain_doc
        assert meta["open_gates"]["C4"] == "OPEN"
        assert meta["open_gates"]["C5"] == "OPEN"
