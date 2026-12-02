"""Phase 7.6, 7.7 & 7.8 — Orchestration ordering, prediction service & provenance tests."""

from __future__ import annotations

from pathlib import Path

from backend.app.core.config import Settings
from backend.app.repositories.case_repository import TrustedCaseRepository
from backend.app.schemas.reliability import CaseReplayScoreRequest
from backend.app.services.reliability_orchestrator import orchestrate_case_scoring
from backend.runtime.decision.threshold_policy import (
    build_threshold_policy_artifact,
    load_threshold_policy_yaml,
)
from backend.runtime.inference.model_loader import TrustedModelLoader
from backend.tests.phase7.test_case_repository import _sample_sealed_case

SYNTH_BUNDLE_DIR = Path("data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth")


def test_orchestrator_runs_full_sequence_with_complete_safe_provenance() -> None:
    case = _sample_sealed_case(case_id="CASE-ORCH-001")
    repo = TrustedCaseRepository(cases=[case])
    loader = TrustedModelLoader(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )
    integrity, _ = loader.load_verified()
    assert integrity.bundle is not None

    pol = build_threshold_policy_artifact(
        policy_id="orch_pol",
        approval_status="APPROVED",
        c4_approved_by_owner=False,
        is_synthetic_non_production=True,
        theta_caution=0.99,
        selection_method="synthetic_val",
        selection_rationale="orch test",
        validation_dataset_split="validation",
        validation_split_manifest_sha256=integrity.bundle.split_manifest.manifest_sha256,
        target_version=integrity.bundle.model_artifact.target_version,
        calibration_version=integrity.bundle.calibrator_artifact.calibration_version,
        uncertainty_notes="synthetic",
    )

    resp = orchestrate_case_scoring(
        req=CaseReplayScoreRequest(
            case_id="CASE-ORCH-001", expected_feature_schema_version="4.7_feature_schema_v1"
        ),
        settings=Settings(environment="test"),
        case_repository=repo,
        model_loader=loader,
        integrity=None,
        policy=pol,
        allow_synthetic_test=True,
        allow_test_policy=True,
        correlation_id="cid-777",
    )

    assert resp.status == "success"
    assert resp.case_id == "CASE-ORCH-001"
    assert resp.state == "TRUST" and resp.label == "No elevated bust signal"
    assert resp.abstained is False and resp.p_bust is not None
    assert resp.provenance["source"]["case_id"] == "CASE-ORCH-001"
    assert resp.provenance["model"]["model_sha256"] == integrity.bundle.model_artifact.artifact_sha256
    assert resp.provenance["model"]["calibrator_sha256"] == integrity.bundle.calibrator_artifact.artifact_sha256
    assert resp.provenance["decision"]["correlation_id"] == "cid-777"
    assert resp.provenance["decision"]["advanced_ood_status"] == "DEFERRED"


def test_orchestrator_aborts_on_schema_mismatch_or_unapproved_policy() -> None:
    case = _sample_sealed_case(case_id="CASE-ORCH-002")
    repo = TrustedCaseRepository(cases=[case])
    loader = TrustedModelLoader(
        SYNTH_BUNDLE_DIR, runtime_mode="synthetic_test", allow_synthetic_in_test_mode=True
    )

    # Incompatible expected_feature_schema_version stops prediction & abstains safely
    r_schema = orchestrate_case_scoring(
        req=CaseReplayScoreRequest(
            case_id="CASE-ORCH-002", expected_feature_schema_version="4.99_other"
        ),
        settings=Settings(environment="test"),
        case_repository=repo,
        model_loader=loader,
        integrity=None,
        policy=load_threshold_policy_yaml(),
        allow_synthetic_test=True,
        allow_test_policy=False,
    )
    assert r_schema.state == "ABSTAIN" and r_schema.abstained is True and r_schema.p_bust is None
    assert "SCHEMA_MISMATCH" in r_schema.reason_codes

    # Production mode blocks synthetic bundle & PROPOSED policy -> ABSTAIN
    prod_loader = TrustedModelLoader(SYNTH_BUNDLE_DIR, runtime_mode="production")
    r_prod = orchestrate_case_scoring(
        req=CaseReplayScoreRequest(case_id="CASE-ORCH-002"),
        settings=Settings(environment="test"),
        case_repository=repo,
        model_loader=prod_loader,
        integrity=None,
        policy=load_threshold_policy_yaml(),
        allow_synthetic_test=False,
    )
    assert r_prod.state == "ABSTAIN" and r_prod.abstained is True and r_prod.p_bust is None
    assert "ARTIFACT_SYNTHETIC_IN_PROD" in r_prod.reason_codes
    assert "POLICY_NOT_APPROVED" in r_prod.reason_codes
