"""Phase 7.1, 7.2 & 7.3 — Architecture boundaries, request schema & response contract tests."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.schemas.reliability import CaseReplayScoreRequest, ReliabilityScoreResponse


def test_routes_contain_zero_ml_training_or_direct_data_access() -> None:
    for route_file in Path("backend/app/api/routes").glob("*.py"):
        src = route_file.read_text(encoding="utf-8")
        tree = ast.parse(src)
        imported = [
            node.module or ""
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        ]
        assert not any("lightgbm" in mod or "model_training" in mod or "sklearn" in mod for mod in imported)
        assert "LGBMClassifier" not in src
        assert "fit(" not in src


def test_case_replay_request_schema_enforces_safe_case_id_and_rejects_extras() -> None:
    ok = CaseReplayScoreRequest(
        case_id="CASE-SYNTH-001",
        expected_feature_schema_version="4.7_feature_schema_v1",
    )
    assert ok.case_id == "CASE-SYNTH-001"
    assert CaseReplayScoreRequest(case_id="CASE_ONLY_01").expected_feature_schema_version is None

    for bad_id in ("", "ab", "../secret/case", r"D:\temp\case", "case/sub", "case with space"):
        with pytest.raises(ValidationError):
            CaseReplayScoreRequest(case_id=bad_id)

    # Extra verification label or artifact path rejected strictly
    with pytest.raises(ValidationError):
        CaseReplayScoreRequest(case_id="CASE-001", y_bust=1)  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        CaseReplayScoreRequest(case_id="CASE-001", model_artifact_path="/tmp/bad.json")  # type: ignore[call-arg]


def test_reliability_response_schema_exposes_phase7_fields() -> None:
    resp = ReliabilityScoreResponse(
        decision="ABSTAIN",
        decision_label="ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE",
        p_bust=None,
        calibrated=False,
        ood_detected=False,
        input_provenance_sha256="a" * 64,
        state="ABSTAIN",
        abstained=True,
        label="ABSTAIN",
        reason_codes=["POLICY_NOT_APPROVED"],
        status="success",
        case_id="CASE-001",
        target_id="bust_binary_event",
        provenance={"case_id": "CASE-001"},
    )
    assert resp.status == "success"
    assert resp.case_id == "CASE-001"
    assert resp.abstained is True
    assert resp.p_bust is None
