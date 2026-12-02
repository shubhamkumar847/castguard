"""CASTGUARD Phase 4.4 & 4.5 — Integrated Part 1 Pipeline, Independent Label Validation & Handoff."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.phase4_target.error_engine import (
    ERROR_ENGINE_VERSION,
    SIGN_CONVENTION,
    ErrorInputRecord,
    ForecastErrorEngine,
)
from backend.phase4_target.target_spec import (
    TargetDefinitionSpec,
    target_contract_metadata,
)
from backend.phase4_target.threshold_engine import (
    ThresholdApplicationEngine,
    ThresholdConfiguration,
)
from backend.phase4_target.versioning import Part1VersionBundle, build_part1_version_manifest
from backend.pipelines.contracts import ContractValidationError, compute_config_digest
from backend.pipelines.labeling import (
    BustLabelEngine,
    LabelEngineResult,
    LabelingApprovalContract,
    LabelPairInput,
    assert_features_free_of_label_leakage,
)

LABEL_PIPELINE_VERSION = "4.4_label_pipeline_v1"
LABEL_SCHEMA_VERSION = "4.4_label_schema_v1"


class Part1ValidationSummary(BaseModel):
    """Independent Stage 4.5 verification receipt cross-checking 4.2+4.3 vs 4.4 engine."""

    model_config = ConfigDict(extra="forbid")

    cross_verification_passed: bool
    records_cross_checked: int
    mismatches_detected: int
    deterministic_repeat_sha256_match: bool
    leakage_guard_verified: bool
    hand_calculated_cases_passed: int
    excluded_records_accounted: int


class Part1ExecutionPackage(BaseModel):
    """Complete output of Stage 4.1->4.6 execution including Stage 4.5 audit & 4.6 versions."""

    model_config = ConfigDict(extra="forbid")

    target_spec: TargetDefinitionSpec
    threshold_config: ThresholdConfiguration
    label_result: LabelEngineResult
    validation_summary: Part1ValidationSummary
    version_bundle: Part1VersionBundle
    hand_calculated_verification: list[dict[str, Any]]


def execute_part1_pipeline(
    records: list[ErrorInputRecord],
    target_spec: TargetDefinitionSpec,
    threshold_cfg: ThresholdConfiguration,
    *,
    strict_temporal_failure: bool = True,
    strict_duplicate_failure: bool = True,
) -> Part1ExecutionPackage:
    """Connect 4.1 -> 4.2 -> 4.3 -> 4.4 (BustLabelEngine) -> 4.5 Validation -> 4.6 Versioning."""
    target_spec.assert_permitted()
    threshold_cfg.assert_permitted_for_application()
    if threshold_cfg.formula_id != target_spec.formula_id or threshold_cfg.tau_mm is None:
        raise ContractValidationError("Stage 4.1 TargetSpec and Stage 4.3 ThresholdConfiguration do not align.")

    input_sha = hashlib.sha256(
        json.dumps([r.model_dump(mode="json") for r in records], sort_keys=True).encode("utf-8")
    ).hexdigest()

    # Reuse Phase 3 deterministic BustLabelEngine (4.4)
    approval_contract = LabelingApprovalContract(
        c4_approved_by_owner=target_spec.c4_approved_by_owner and threshold_cfg.c4_approved_by_owner,
        is_synthetic_non_production=target_spec.is_synthetic_non_production and threshold_cfg.is_synthetic_non_production,
        contract_version=LABEL_SCHEMA_VERSION,
        formula_id=target_spec.formula_id,
        tau_mm=threshold_cfg.tau_mm,
        tau_under_mm=threshold_cfg.tau_under_mm,
        min_obs_floor_mm=threshold_cfg.min_obs_floor_mm,
        require_complete_event=True,
    )
    pair_inputs = [
        LabelPairInput(
            event_id=r.event_id,
            cell_index=r.cell_index,
            product=r.product,
            issue_time_utc=r.issue_time_utc,
            lead_day=r.lead_day,
            valid_window_start_utc=r.valid_window_start_utc,
            valid_window_end_utc=r.valid_window_end_utc,
            member_precip_mm=r.member_precip_mm,
            obs_imd_mm=r.obs_imd_mm,
            event_complete=r.event_complete,
        )
        for r in records
    ]

    engine = BustLabelEngine()
    res_primary = engine.generate_labels(
        pair_inputs,
        approval_contract,
        strict_temporal_failure=strict_temporal_failure,
        strict_duplicate_failure=strict_duplicate_failure,
    )
    # Determinism check (4.5)
    res_repeat = engine.generate_labels(
        list(reversed(pair_inputs)),
        approval_contract,
        strict_temporal_failure=strict_temporal_failure,
        strict_duplicate_failure=strict_duplicate_failure,
    )
    det_match = res_primary.quality_report.labels_sha256 == res_repeat.quality_report.labels_sha256

    # Stage 4.5 independent cross-verification using Stage 4.2 + 4.3 step-by-step path
    err_engine = ForecastErrorEngine()
    thresh_engine = ThresholdApplicationEngine()
    input_by_key = {(r.event_id, r.cell_index): r for r in records}
    mismatches = 0
    for lbl in res_primary.labels:
        src = input_by_key[(lbl.event_id, lbl.cell_index)]
        e_rec = err_engine.compute_single_error(src, target_spec)
        t_out = thresh_engine.apply(e_rec, threshold_cfg, target_spec)
        if t_out.y_bust != lbl.y_bust or t_out.y_bust_under != lbl.y_bust_under:
            mismatches += 1

    hand_checks = err_engine.verify_hand_calculated_examples(target_spec)

    # Leakage guard check (4.5 requirement #12)
    leak_ok = False
    try:
        assert_features_free_of_label_leakage(["fcst_ens_mean_mm", "y_bust"])
    except ContractValidationError:
        leak_ok = True

    val_summary = Part1ValidationSummary(
        cross_verification_passed=(mismatches == 0 and det_match and leak_ok),
        records_cross_checked=len(res_primary.labels),
        mismatches_detected=mismatches,
        deterministic_repeat_sha256_match=det_match,
        leakage_guard_verified=leak_ok,
        hand_calculated_cases_passed=len(hand_checks),
        excluded_records_accounted=len(res_primary.excluded),
    )

    cfg_digest = compute_config_digest(
        {
            "target_spec": target_spec.model_dump(mode="json"),
            "threshold_cfg": threshold_cfg.model_dump(mode="json"),
        }
    )
    ver_bundle = build_part1_version_manifest(
        target_version=target_spec.target_version,
        error_engine_version=ERROR_ENGINE_VERSION,
        threshold_config_version=threshold_cfg.threshold_version,
        label_engine_version=LABEL_PIPELINE_VERSION,
        label_schema_version=LABEL_SCHEMA_VERSION,
        input_dataset_sha256=input_sha,
        output_labels_sha256=res_primary.quality_report.labels_sha256,
        processing_config_digest=cfg_digest,
        c4_approved_by_owner=target_spec.c4_approved_by_owner,
        is_synthetic_non_production=target_spec.is_synthetic_non_production,
    )

    return Part1ExecutionPackage(
        target_spec=target_spec,
        threshold_config=threshold_cfg,
        label_result=res_primary,
        validation_summary=val_summary,
        version_bundle=ver_bundle,
        hand_calculated_verification=hand_checks,
    )


def build_part1_governance_handoff_manifest(
    *,
    pkg: Part1ExecutionPackage | None = None,
) -> dict[str, Any]:
    """Build machine-readable Part 1 -> Part 2 handoff contract matching Section 4 schema."""
    pending_spec = TargetDefinitionSpec(formula_id="T1", c4_approved_by_owner=False, is_synthetic_non_production=False)
    return {
        "handoff_version": "4.6_part1_handoff_v1",
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "handoff_status": "READY_FOR_OWNER_REVIEW_C4_C5_GATED",
        "part2_authorized_to_start": False,
        "authorization_rule": "Part 2 (4.7-4.15) blocked pending Project Owner review & formal C4 approval for production labels.",
        "target_contract": target_contract_metadata(pending_spec),
        "error_contract": {
            "error_engine_version": ERROR_ENGINE_VERSION,
            "formula": "signed_error_mm = fcst_ens_mean_mm - obs_imd_mm; abs_error_mm = |F - O|; underprediction_excess_mm = O - F",
            "sign_convention": SIGN_CONVENTION,
            "units": "mm/day",
            "spatial_temporal_matching": "0.25-deg Indian mainland cells (129x135) on exact 03:00-03:00 UTC lossless Leads 1-9",
        },
        "threshold_contract": {
            "threshold_version": "4.3_threshold_config_v1",
            "c4_approved_by_owner": False,
            "status": "BLOCKED_C4_OPEN",
            "tau_mm": None,
            "units": "mm/day",
            "boundary_rule": "strict_greater_than",
            "category_labels": {"0": "NON_BUST", "1": "BUST"},
        },
        "label_schema": {
            "schema_version": LABEL_SCHEMA_VERSION,
            "primary_keys": ["event_id", "cell_index"],
            "fields": {
                "event_id": "string",
                "cell_index": "integer (0..17414)",
                "issue_time_utc": "ISO-8601 UTC datetime (00Z only)",
                "lead_day": "integer (1..9)",
                "formula_id": "enum(T1, T2, T3b)",
                "tau_mm": "float > 0.0 mm/day",
                "y_bust": "integer enum(0, 1)",
                "y_bust_under": "nullable integer enum(0, 1) (T3b only)",
                "config_digest": "sha256 hex",
            },
        },
        "version_manifest": pkg.version_bundle.model_dump(mode="json")
        if pkg is not None
        else {
            "target_version": "4.1_target_spec_v1",
            "error_engine_version": ERROR_ENGINE_VERSION,
            "threshold_config_version": "4.3_threshold_config_v1",
            "label_engine_version": LABEL_PIPELINE_VERSION,
            "label_schema_version": LABEL_SCHEMA_VERSION,
            "c4_approved_by_owner": False,
            "compatible_part2_contract_versions": ["4.7_feature_schema_v1"],
        },
        "dataset_provenance": {
            "phase0_sample_manifest": "data/reports/phase0/access_manifest.json",
            "production_multiyear_2000_2019_status": "BLOCKED_C5_OPEN",
            "synthetic_verification_run": pkg.label_result.quality_report.model_dump(mode="json") if pkg else None,
        },
        "validation_evidence": {
            "synthetic_pipeline_validation": pkg.validation_summary.model_dump(mode="json") if pkg else None,
            "hand_calculated_error_cases": pkg.hand_calculated_verification if pkg else [],
        },
        "compatibility_contract": {
            "shared_join_keys": ["event_id", "cell_index", "issue_time_utc", "lead_day"],
            "forbidden_feature_fields": ["y_bust", "y_bust_under", "obs_imd_mm", "abs_error_mm", "signed_error_mm"],
        },
        "known_limitations": [
            "C4 remains OPEN: No production BUST target formula or numeric tau threshold is frozen.",
            "C5 remains OPEN: Restricted multi-year 2000-2019 IMD bulk ingestion & derived data persistence remain blocked.",
            "AUD-013 remains UNRESOLVED.",
        ],
    }
