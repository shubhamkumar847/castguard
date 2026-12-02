"""CASTGUARD Phase 3 — Integrated End-to-End Pipeline Orchestrator (`3.1`–`3.11`).

Connects Stage 3.4 (Adapters & Integrity) -> Stage 3.5 (Temporal/Spatial Normalization)
-> Stage 3.6 (Causal Features & Anti-Leakage) -> Gated Stages 3.7–3.10 (C4/C5 BLOCKED)
-> Stage 3.11 (Cross-Stage Quality/Audit Gates & Restricted Governance Enforcement).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import datetime as dt
import json
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import ValidationError

from backend.app.core.config import Settings
from backend.app.schemas.reliability import ReliabilityScoreRequest
from backend.app.services.reliability_service import RuntimeArtifactState, score_reliability
from backend.pipelines.adapters import (
    GEFSv12ReforecastAdapter,
    GuardedImdVerificationStub,
    verify_manifest_files,
)
from backend.pipelines.calibration import (
    CalibrationAndOodEngine,
    CalibrationArtifactBundle,
    CalibrationConfig,
)
from backend.pipelines.causality import (
    CausalFeatureRequest,
    compute_bust_labels_guarded,
    compute_causal_ensemble_features,
)
from backend.pipelines.labeling import (
    BustLabelEngine,
    LabelingApprovalContract,
    LabelPairInput,
    LabelQualityReport,
)
from backend.pipelines.qa_controls import OperationalQaAuditor
from backend.pipelines.training import (
    LabeledTrainingSample,
    ModelTrainingConfig,
    ModelTrainingPipeline,
    TrainedModelArtifact,
)
from backend.pipelines.contracts import (
    APPROVED_C1_MEMBERS,
    APPROVED_C1_PRODUCT,
    APPROVED_IMD_SHAPE,
    BlockedDecisionError,
    CausalForecastCellRecord,
    ContractValidationError,
    DataDirectoryLayout,
    DatasetManifest,
    DataQualitySummary,
    NormalizedEventRecord,
    ProvenanceRecord,
    RestrictedDataAccessError,
    compute_config_digest,
)
from backend.pipelines.processors import (
    compare_spatial_mask_drift,
    deaccumulate_03utc_window,
    extract_india_subgrid,
    sanitize_restricted_log_context,
)
from backend.pipelines.stage_contracts import (
    AuditLogEntry,
    PipelineExecutionAudit,
    PipelineRunConfig,
    Stage34IngestionOutput,
    Stage35NormalizationOutput,
    Stage36CausalOutput,
    StageValidationResult,
)
from backend.pipelines.validators import (
    FORBIDDEN_FUTURE_OR_TARGET_FIELDS,
    expected_03utc_window,
    validate_forecast_product_identity,
    validate_lead_day,
    validate_spatial_grid_metadata,
    validate_temporal_matching,
)


@dataclass
class Phase3ReplayInputs:
    """In-memory forecast step lattice & optional manifest payload passed from Stage 3.4 -> 3.6."""

    member_step_fields: dict[str, dict[tuple[int, int], np.ndarray]]
    gefs_lats_desc: np.ndarray
    gefs_lons_asc: np.ndarray
    imd_lats_asc: np.ndarray
    imd_lons_asc: np.ndarray
    valid_mask_2d: np.ndarray | None = None
    reference_mask_2d: np.ndarray | None = None
    window_start_utc: dt.datetime | None = None
    window_end_utc: dt.datetime | None = None
    feature_available_utc: dt.datetime | None = None
    extra_metadata_keys: list[str] = field(default_factory=list)
    manifest: DatasetManifest | None = None
    manifest_base_dir: Path | None = None
    sample_cell_limit: int = 5
    synthetic_ml_pairs: list[LabelPairInput] | None = None
    synthetic_label_contract: LabelingApprovalContract | None = None


class Phase3PipelineOrchestrator:
    """Deterministic, fail-closed orchestrator connecting Phase 3 sub-phases end to end."""

    def __init__(self, adapter: GEFSv12ReforecastAdapter | None = None) -> None:
        self._gefs_adapter = adapter or GEFSv12ReforecastAdapter()

    @staticmethod
    def _audit_entry(
        run_id: str,
        stage_id: str,
        event: str,
        level: str = "INFO",
        context: dict[str, Any] | None = None,
    ) -> AuditLogEntry:
        clean_ctx = sanitize_restricted_log_context(context or {})
        return AuditLogEntry(
            run_id=run_id,
            stage_id=stage_id,
            level=level,  # type: ignore[arg-type]
            event=event,
            context=clean_ctx,
        )

    def _run_stage_34(
        self,
        config: PipelineRunConfig,
        config_digest: str,
        inputs: Phase3ReplayInputs | None,
        audit_logs: list[AuditLogEntry],
    ) -> Stage34IngestionOutput:
        checks: list[str] = []
        try:
            t0 = validate_forecast_product_identity(config.product, config.members, config.issue_time_utc)
            checks.append("c1_product_cycle_members_valid")
            validate_lead_day(config.lead_day)
            checks.append("c2_lead_day_within_1_to_9")

            plan = self._gefs_adapter.build_download_plan(t0, config.members)
            checks.append("gefsv12_download_plan_built")

            imd_guard = GuardedImdVerificationStub(
                c5_cleared=False,
                allow_synthetic_fixture=config.allow_synthetic_fixture,
            )
            if config.attempt_live_imd_ingestion:
                imd_guard.assert_access_permitted()

            imd_mode: str = "SYNTHETIC_FIXTURE_ONLY" if config.allow_synthetic_fixture else "BLOCKED_C5_OPEN"
            checks.append("c5_live_imd_ingestion_blocked")

            verified_count = 0
            verified_bytes = 0
            manifest_digest = compute_config_digest({"plan": plan, "config_digest": config_digest})

            if inputs is not None and inputs.manifest is not None:
                if inputs.manifest_base_dir is None:
                    raise ContractValidationError("manifest_base_dir is required when manifest is provided.")
                verify_summary = verify_manifest_files(inputs.manifest, inputs.manifest_base_dir)
                verified_count = int(verify_summary["verified_count"])
                verified_bytes = int(verify_summary["total_bytes"])
                manifest_digest = compute_config_digest(json.loads(inputs.manifest.to_json()))
                checks.append("manifest_sha256_and_size_verified")

            provenance = ProvenanceRecord(
                run_id=config.run_id,
                dataset_id=f"{APPROVED_C1_PRODUCT}_{t0.strftime('%Y%m%d%H')}",
                source="synthetic_replay" if config.allow_synthetic_fixture else "noaa_gefs_reforecast_plan",
                version="C1_OptionA_v1",
                retrieval_utc=dt.datetime.now(dt.timezone.utc),
                checksum_sha256=manifest_digest,
                processing_config_hash=config_digest,
                code_version=config.code_version,
                missingness_rate=0.0,
                quality_flags=[f"imd_mode={imd_mode}"],
            )
            audit_logs.append(
                self._audit_entry(
                    config.run_id,
                    "3.4",
                    "STAGE_34_PASSED",
                    context={
                        "planned_members": len(plan),
                        "verified_files": verified_count,
                        "imd_mode": imd_mode,
                    },
                )
            )
            return Stage34IngestionOutput(
                validation=StageValidationResult(
                    stage_id="3.4",
                    stage_name="Data Ingestion Adapters & Integrity",
                    workability="PREPARATION_ONLY",
                    status="PASSED",
                    checks_passed=checks,
                    metrics={
                        "planned_member_files": len(plan),
                        "verified_file_count": verified_count,
                        "verified_total_bytes": verified_bytes,
                    },
                    blocked_reason="Live multi-year IMD bulk ingestion remains BLOCKED under C5_OPEN",
                    config_digest=config_digest,
                ),
                provenance=provenance,
                planned_urls=plan,
                verified_file_count=verified_count,
                verified_total_bytes=verified_bytes,
                source_manifest_sha256=manifest_digest,
                imd_access_mode=imd_mode,  # type: ignore[arg-type]
            )
        except (ContractValidationError, BlockedDecisionError, RestrictedDataAccessError, ValidationError, FileNotFoundError) as exc:
            err_code = "C5_OPEN_BLOCKED" if isinstance(exc, BlockedDecisionError) else type(exc).__name__
            audit_logs.append(
                self._audit_entry(
                    config.run_id,
                    "3.4",
                    "STAGE_34_FAILED",
                    level="ERROR",
                    context={"error_code": err_code, "message": str(exc)},
                )
            )
            return Stage34IngestionOutput(
                validation=StageValidationResult(
                    stage_id="3.4",
                    stage_name="Data Ingestion Adapters & Integrity",
                    workability="PREPARATION_ONLY",
                    status="FAILED",
                    checks_passed=checks,
                    error_code=err_code,
                    error_message=str(exc),
                    config_digest=config_digest,
                )
            )

    def _run_stage_35(
        self,
        config: PipelineRunConfig,
        config_digest: str,
        stage_34_out: Stage34IngestionOutput,
        inputs: Phase3ReplayInputs,
        audit_logs: list[AuditLogEntry],
    ) -> tuple[Stage35NormalizationOutput, dict[str, np.ndarray] | None]:
        checks: list[str] = []
        if stage_34_out.validation.status != "PASSED" or stage_34_out.source_manifest_sha256 is None:
            return (
                Stage35NormalizationOutput(
                    validation=StageValidationResult(
                        stage_id="3.5",
                        stage_name="Temporal Alignment & Spatial Normalization",
                        workability="WORKABLE_WITH_LIMITATIONS",
                        status="FAILED",
                        error_code="UPSTREAM_STAGE_34_FAILED",
                        error_message="Stage 3.5 cannot execute because Stage 3.4 failed.",
                        config_digest=config_digest,
                    )
                ),
                None,
            )

        try:
            t0 = config.issue_time_utc.astimezone(dt.timezone.utc)
            exp_start, exp_end = expected_03utc_window(t0, config.lead_day)
            win_start = inputs.window_start_utc or exp_start
            win_end = inputs.window_end_utc or exp_end
            validated_start, validated_end = validate_temporal_matching(t0, config.lead_day, win_start, win_end)
            checks.append("exact_03utc_window_verified")

            spatial_meta = validate_spatial_grid_metadata(
                inputs.imd_lats_asc,
                inputs.imd_lons_asc,
                inputs.valid_mask_2d,
            )
            checks.append("spatial_lattice_025deg_129x135_verified")

            mask_drift: dict[str, Any] | None = None
            if inputs.reference_mask_2d is not None and inputs.valid_mask_2d is not None:
                mask_drift = compare_spatial_mask_drift(inputs.reference_mask_2d, inputs.valid_mask_2d)
                checks.append("spatial_mask_drift_audited")

            # Verify exact 5 members present
            if tuple(sorted(inputs.member_step_fields.keys())) != APPROVED_C1_MEMBERS:
                raise ContractValidationError(
                    f"Stage 3.5 requires exact 5 C1 members {APPROVED_C1_MEMBERS}, got {sorted(inputs.member_step_fields.keys())}."
                )

            member_india_grids: dict[str, np.ndarray] = {}
            total_clamps = 0
            min_diff = 0.0
            last_dq: DataQualitySummary | None = None

            for member in APPROVED_C1_MEMBERS:
                global_24h, member_dq = deaccumulate_03utc_window(
                    inputs.member_step_fields[member],
                    config.lead_day,
                    valid_mask_2d=None,
                )
                india_24h = extract_india_subgrid(
                    global_24h,
                    inputs.gefs_lats_desc,
                    inputs.gefs_lons_asc,
                    inputs.imd_lats_asc,
                    inputs.imd_lons_asc,
                )
                if inputs.valid_mask_2d is not None:
                    valid_vals = india_24h[np.asarray(inputs.valid_mask_2d, dtype=bool)]
                    if np.any(np.isnan(valid_vals)) or np.any(valid_vals < 0.0):
                        raise ContractValidationError(f"Invalid subgrid precipitation values for member {member}.")
                member_india_grids[member] = india_24h
                total_clamps += member_dq.quantization_clamp_count
                min_diff = min(min_diff, member_dq.min_preclamp_diff_mm)
                last_dq = member_dq

            checks.append("lossless_03z_deaccumulation_complete")
            checks.append("india_subgrid_exact_registration_complete")

            mask_bool = (
                np.asarray(inputs.valid_mask_2d, dtype=bool)
                if inputs.valid_mask_2d is not None
                else np.ones(APPROVED_IMD_SHAPE, dtype=bool)
            )
            valid_coords = np.argwhere(mask_bool)
            valid_cells_count = int(valid_coords.shape[0])

            event_id = f"ev_{t0.strftime('%Y%m%d%H')}_d{config.lead_day}"
            header = NormalizedEventRecord(
                event_id=event_id,
                issue_time_utc=t0,
                lead_day=config.lead_day,
                valid_window_start_utc=validated_start,
                valid_window_end_utc=validated_end,
                source_manifest_sha256=stage_34_out.source_manifest_sha256,
            )

            sample_cells: list[CausalForecastCellRecord] = []
            for idx, (r, c) in enumerate(valid_coords[: max(0, inputs.sample_cell_limit)]):
                sample_cells.append(
                    CausalForecastCellRecord(
                        event_id=event_id,
                        cell_index=idx,
                        lat=float(inputs.imd_lats_asc[r]),
                        lon=float(inputs.imd_lons_asc[c]),
                        fcst_c00_mm=float(member_india_grids["c00"][r, c]),
                        fcst_p01_mm=float(member_india_grids["p01"][r, c]),
                        fcst_p02_mm=float(member_india_grids["p02"][r, c]),
                        fcst_p03_mm=float(member_india_grids["p03"][r, c]),
                        fcst_p04_mm=float(member_india_grids["p04"][r, c]),
                    )
                )

            agg_dq = DataQualitySummary(
                valid_cells_evaluated=valid_cells_count,
                nan_count=0,
                negative_after_clamp_count=0,
                quantization_clamp_count=total_clamps,
                min_preclamp_diff_mm=min_diff,
                masked_cells_excluded=int(APPROVED_IMD_SHAPE[0] * APPROVED_IMD_SHAPE[1] - valid_cells_count),
                flags=last_dq.flags if last_dq and total_clamps > 0 else [],
            )

            audit_logs.append(
                self._audit_entry(
                    config.run_id,
                    "3.5",
                    "STAGE_35_PASSED",
                    context={
                        "event_id": event_id,
                        "valid_cells": valid_cells_count,
                        "quantization_clamps": total_clamps,
                        "min_preclamp_diff_mm": min_diff,
                    },
                )
            )
            return (
                Stage35NormalizationOutput(
                    validation=StageValidationResult(
                        stage_id="3.5",
                        stage_name="Temporal Alignment & Spatial Normalization",
                        workability="WORKABLE_WITH_LIMITATIONS",
                        status="PASSED",
                        checks_passed=checks,
                        metrics={
                            "valid_cells": valid_cells_count,
                            "total_quantization_clamps": total_clamps,
                            "min_preclamp_diff_mm": min_diff,
                            "shape": list(APPROVED_IMD_SHAPE),
                        },
                        config_digest=config_digest,
                    ),
                    event_header=header,
                    data_quality=agg_dq,
                    spatial_metadata=spatial_meta,
                    mask_drift_report=mask_drift,
                    valid_cell_records_count=valid_cells_count,
                    sample_cell_records=sample_cells,
                ),
                member_india_grids,
            )
        except (ContractValidationError, ValidationError, KeyError, IndexError) as exc:
            audit_logs.append(
                self._audit_entry(
                    config.run_id,
                    "3.5",
                    "STAGE_35_FAILED",
                    level="ERROR",
                    context={"error_code": type(exc).__name__, "message": str(exc)},
                )
            )
            return (
                Stage35NormalizationOutput(
                    validation=StageValidationResult(
                        stage_id="3.5",
                        stage_name="Temporal Alignment & Spatial Normalization",
                        workability="WORKABLE_WITH_LIMITATIONS",
                        status="FAILED",
                        checks_passed=checks,
                        error_code=type(exc).__name__,
                        error_message=str(exc),
                        config_digest=config_digest,
                    )
                ),
                None,
            )

    def _run_stage_36(
        self,
        config: PipelineRunConfig,
        config_digest: str,
        stage_35_out: Stage35NormalizationOutput,
        inputs: Phase3ReplayInputs,
        audit_logs: list[AuditLogEntry],
    ) -> Stage36CausalOutput:
        checks: list[str] = []
        if stage_35_out.validation.status != "PASSED" or stage_35_out.event_header is None:
            return Stage36CausalOutput(
                validation=StageValidationResult(
                    stage_id="3.6",
                    stage_name="Causal Features & Anti-Leakage Verification",
                    workability="PREPARATION_ONLY",
                    status="FAILED",
                    error_code="UPSTREAM_STAGE_35_FAILED",
                    error_message="Stage 3.6 halted fail-closed because Stage 3.5 did not pass.",
                    config_digest=config_digest,
                )
            )

        try:
            t0 = stage_35_out.event_header.issue_time_utc
            avail_ts = inputs.feature_available_utc or t0
            vectors: list[dict[str, Any]] = []

            for cell in stage_35_out.sample_cell_records:
                req = CausalFeatureRequest(
                    product=APPROVED_C1_PRODUCT,
                    issue_time_utc=t0,
                    lead_day=config.lead_day,
                    feature_available_utc=avail_ts,
                    member_precip_mm={
                        "c00": cell.fcst_c00_mm,
                        "p01": cell.fcst_p01_mm,
                        "p02": cell.fcst_p02_mm,
                        "p03": cell.fcst_p03_mm,
                        "p04": cell.fcst_p04_mm,
                    },
                    extra_metadata_keys=inputs.extra_metadata_keys,
                )
                vec = compute_causal_ensemble_features(req)
                vectors.append(vec.model_dump())

            checks.append("t_avail_lte_t0_verified")
            checks.append("zero_verification_or_target_leakage_verified")
            checks.append("causal_5_member_statistics_computed")

            audit_logs.append(
                self._audit_entry(
                    config.run_id,
                    "3.6",
                    "STAGE_36_PASSED",
                    context={"evaluated_sample_cells": len(vectors)},
                )
            )
            return Stage36CausalOutput(
                validation=StageValidationResult(
                    stage_id="3.6",
                    stage_name="Causal Features & Anti-Leakage Verification",
                    workability="PREPARATION_ONLY",
                    status="PASSED",
                    checks_passed=checks,
                    metrics={"evaluated_sample_cells": len(vectors)},
                    config_digest=config_digest,
                ),
                evaluated_cells=len(vectors),
                sample_feature_vectors=vectors,
                leakage_fields_checked=sorted(FORBIDDEN_FUTURE_OR_TARGET_FIELDS),
            )
        except (ContractValidationError, ValidationError) as exc:
            audit_logs.append(
                self._audit_entry(
                    config.run_id,
                    "3.6",
                    "STAGE_36_FAILED",
                    level="ERROR",
                    context={"error_code": type(exc).__name__, "message": str(exc)},
                )
            )
            return Stage36CausalOutput(
                validation=StageValidationResult(
                    stage_id="3.6",
                    stage_name="Causal Features & Anti-Leakage Verification",
                    workability="PREPARATION_ONLY",
                    status="FAILED",
                    checks_passed=checks,
                    error_code=type(exc).__name__,
                    error_message=str(exc),
                    config_digest=config_digest,
                )
            )

    def _run_stages_37_to_310(
        self,
        config: PipelineRunConfig,
        config_digest: str,
        stage_35_out: Stage35NormalizationOutput,
        stage_36_out: Stage36CausalOutput,
        inputs: Phase3ReplayInputs | None,
        audit_logs: list[AuditLogEntry],
    ) -> tuple[
        list[StageValidationResult],
        dict[str, Any] | None,
        dict[str, Any] | None,
        dict[str, Any] | None,
        dict[str, Any] | None,
        Any,
        Any,
        Any,
        ReliabilityScoreRequest | None,
    ]:
        """Connect Stages 3.7->3.8->3.9->3.10 with fail-closed C4/C5 gates or explicit synthetic replay."""
        upstream_ok = stage_36_out.validation.status == "PASSED"
        sample_rt_req: ReliabilityScoreRequest | None = None
        if upstream_ok and stage_35_out.sample_cell_records and stage_35_out.event_header is not None:
            c0 = stage_35_out.sample_cell_records[0]
            sample_rt_req = ReliabilityScoreRequest(
                product=APPROVED_C1_PRODUCT,
                issue_time_utc=stage_35_out.event_header.issue_time_utc,
                lead_day=config.lead_day,
                lat=c0.lat,
                lon=c0.lon,
                feature_available_utc=inputs.feature_available_utc or stage_35_out.event_header.issue_time_utc if inputs else stage_35_out.event_header.issue_time_utc,
                member_precip_mm={
                    "c00": c0.fcst_c00_mm,
                    "p01": c0.fcst_p01_mm,
                    "p02": c0.fcst_p02_mm,
                    "p03": c0.fcst_p03_mm,
                    "p04": c0.fcst_p04_mm,
                },
            )

        # Synthetic non-production end-to-end chain when explicitly provided & permitted
        if (
            upstream_ok
            and not config.attempt_bust_labeling
            and inputs is not None
            and inputs.synthetic_ml_pairs is not None
            and inputs.synthetic_label_contract is not None
        ):
            contract = inputs.synthetic_label_contract
            label_res = BustLabelEngine().generate_labels(inputs.synthetic_ml_pairs, contract)
            q_rep = label_res.quality_report

            s37_res = StageValidationResult(
                stage_id="3.7",
                stage_name="Supervised Bust Labeling (Y & frozen tau)",
                workability="BLOCKED",
                status="PASSED",
                checks_passed=["deterministic_labels_generated", "duplicate_and_temporal_checks_passed"],
                metrics={
                    "is_synthetic_non_production": q_rep.is_synthetic_non_production,
                    "valid_labeled_count": q_rep.valid_labeled_count,
                    "positive_prevalence_rate": q_rep.positive_prevalence_rate,
                },
                blocked_reason="C4_OPEN: Production BUST labeling blocked; executed explicit synthetic fixture only.",
                config_digest=config_digest,
            )

            # Build joined training samples strictly from synthetic labels & causal requests
            label_by_key = {(r.event_id, r.cell_index): r for r in label_res.labels}
            pair_by_key = {(p.event_id, p.cell_index): p for p in inputs.synthetic_ml_pairs}
            samples: list[LabeledTrainingSample] = []
            for key, lbl in label_by_key.items():
                pair = pair_by_key[key]
                samples.append(
                    LabeledTrainingSample(
                        event_id=pair.event_id,
                        cell_index=pair.cell_index,
                        lat=15.0 + 0.25 * (pair.cell_index % 10),
                        lon=75.0 + 0.25 * (pair.cell_index % 10),
                        feature_request=CausalFeatureRequest(
                            product=APPROVED_C1_PRODUCT,
                            issue_time_utc=pair.issue_time_utc,
                            lead_day=pair.lead_day,
                            feature_available_utc=pair.issue_time_utc,
                            member_precip_mm=pair.member_precip_mm,
                        ),
                        label=lbl,
                    )
                )

            train_cfg = ModelTrainingConfig(
                model_version="lgbm_synth_v1",
                is_synthetic_non_production=contract.is_synthetic_non_production,
                c4_approved_by_owner=contract.c4_approved_by_owner,
                c5_approved_by_owner=False,
            )
            model_artifact, train_report, cal_samples = ModelTrainingPipeline().train_and_evaluate(samples, train_cfg)
            s38_res = StageValidationResult(
                stage_id="3.8",
                stage_name="LightGBM Training & Chronological Evaluation",
                workability="BLOCKED",
                status="PASSED",
                checks_passed=["purged_chronological_split_9d", "lightgbm_trained", "baselines_compared"],
                metrics={
                    "is_synthetic_non_production": train_report.is_synthetic_non_production,
                    "scientific_skill_claimed": train_report.scientific_skill_claimed,
                    "test_brier_lgbm": train_report.test_metrics_lgbm.brier_score,
                },
                blocked_reason="C4/C5_OPEN: Production ML training blocked; synthetic non-production pipeline verified.",
                config_digest=config_digest,
            )

            cal_cfg = CalibrationConfig(
                calibration_version="cal_synth_platt_v1",
                is_synthetic_non_production=contract.is_synthetic_non_production,
                c4_approved_by_owner=contract.c4_approved_by_owner,
                c5_approved_by_owner=False,
            )
            cal_bundle = CalibrationAndOodEngine().fit_and_evaluate(model_artifact, cal_samples, cal_cfg)
            s39_res = StageValidationResult(
                stage_id="3.9",
                stage_name="Probability Calibration & OOD/ABSTAIN Cutoffs",
                workability="BLOCKED",
                status="PASSED",
                checks_passed=["disjoint_calibration_fit", "reliability_bins_computed", "ood_thresholds_built"],
                metrics={
                    "calibrated_for_production": cal_bundle.calibrated_for_production,
                    "raw_brier": cal_bundle.metrics_report.raw_brier,
                    "calibrated_brier": cal_bundle.metrics_report.calibrated_brier,
                    "calibrated_ece": cal_bundle.metrics_report.calibrated_ece,
                },
                blocked_reason="C4/C5_OPEN: Calibrated production probabilities blocked; framework verified on synthetic fold.",
                config_digest=config_digest,
            )

            # Execute Stage 3.10 runtime scoring using both fail-closed default and synthetic loaded bundle
            assert sample_rt_req is not None
            rt_abstain = score_reliability(sample_rt_req, Settings(), RuntimeArtifactState())
            rt_scored = score_reliability(
                sample_rt_req,
                Settings(),
                RuntimeArtifactState(model=model_artifact, calibration=cal_bundle, allow_unapproved_test_bundle=True),
            )
            s310_res = StageValidationResult(
                stage_id="3.10",
                stage_name="Runtime Scoring & /api/v1/reliability/* Endpoints",
                workability="WORKABLE_WITH_LIMITATIONS",
                status="PASSED" if (rt_abstain.decision == "ABSTAIN" and rt_abstain.p_bust is None) else "FAILED",
                checks_passed=["fail_closed_abstain_verified", "artifact_scoring_policy_verified"],
                metrics={
                    "default_fail_closed_decision": rt_abstain.decision,
                    "synthetic_loaded_decision": rt_scored.decision,
                },
                blocked_reason="C4/C5_OPEN: Production runtime endpoints operate in FAIL_CLOSED_ABSTAIN mode.",
                config_digest=config_digest,
            )
            return (
                [s37_res, s38_res, s39_res, s310_res],
                q_rep.model_dump(mode="json"),
                train_report.model_dump(mode="json"),
                cal_bundle.metrics_report.model_dump(mode="json"),
                rt_scored.model_dump(mode="json"),
                q_rep,
                model_artifact,
                cal_bundle,
                sample_rt_req,
            )

        # Default Production / Governance Mode — Stages 3.7–3.10 remain fail-closed BLOCKED
        results: list[StageValidationResult] = []
        c4_reason = "C4_OPEN: Bust event definition (T1/T2/T3) and frozen tau threshold not approved."
        try:
            compute_bust_labels_guarded(forecast_mm={"c00": 0.0}, observed_mm=None)
        except BlockedDecisionError as exc:
            c4_reason = str(exc)

        status_37 = "BLOCKED" if not config.attempt_bust_labeling else "FAILED"
        results.append(
            StageValidationResult(
                stage_id="3.7",
                stage_name="Supervised Bust Labeling (Y & frozen tau)",
                workability="BLOCKED",
                status="FAILED" if config.attempt_bust_labeling else "BLOCKED",
                blocked_reason=c4_reason,
                error_code="C4_OPEN_BLOCKED" if config.attempt_bust_labeling else None,
                error_message=c4_reason if config.attempt_bust_labeling else None,
                metrics={"upstream_36_passed": upstream_ok},
                config_digest=config_digest,
            )
        )
        audit_logs.append(
            self._audit_entry(
                config.run_id,
                "3.7",
                "STAGE_37_GATE_ENFORCED",
                level="WARNING" if config.attempt_bust_labeling else "INFO",
                context={"status": status_37, "reason": "C4_OPEN"},
            )
        )

        # Check Stage 3.10 fail-closed runtime ABSTAIN behavior even while calibrated scoring is BLOCKED
        rt_default_abstain_ok = False
        rt_sample_dict: dict[str, Any] | None = None
        if sample_rt_req is not None:
            rt_resp = score_reliability(sample_rt_req, Settings(), RuntimeArtifactState())
            rt_default_abstain_ok = rt_resp.decision == "ABSTAIN" and rt_resp.p_bust is None
            rt_sample_dict = rt_resp.model_dump(mode="json")

        gated_specs = [
            ("3.8", "LightGBM Training & Chronological Evaluation", "C4_OPEN, C5_OPEN, UPSTREAM_3.7_BLOCKED", {"upstream_36_passed": upstream_ok}),
            ("3.9", "Probability Calibration & OOD/ABSTAIN Cutoffs", "C4_OPEN, C5_OPEN, UPSTREAM_3.8_BLOCKED", {"upstream_36_passed": upstream_ok}),
            (
                "3.10",
                "Runtime Scoring & /api/v1/reliability/* Endpoints",
                "C4_OPEN, C5_OPEN, UPSTREAM_3.9_BLOCKED (Fail-Closed ABSTAIN Runtime Service Active)",
                {"upstream_36_passed": upstream_ok, "abstain_runtime_service_verified": rt_default_abstain_ok},
            ),
        ]
        for sid, sname, reason, mets in gated_specs:
            results.append(
                StageValidationResult(
                    stage_id=sid,
                    stage_name=sname,
                    workability="BLOCKED",
                    status="BLOCKED",
                    blocked_reason=reason,
                    metrics=mets,
                    config_digest=config_digest,
                )
            )
        return results, None, None, None, rt_sample_dict, None, None, None, sample_rt_req

    def _run_stage_311(
        self,
        config: PipelineRunConfig,
        config_digest: str,
        executed_stages: list[StageValidationResult],
        audit_logs: list[AuditLogEntry],
        *,
        label_report: LabelQualityReport | None = None,
        model_artifact: TrainedModelArtifact | None = None,
        calibration_bundle: CalibrationArtifactBundle | None = None,
        sample_runtime_req: ReliabilityScoreRequest | None = None,
    ) -> tuple[StageValidationResult, dict[str, Any]]:
        """Stage 3.11: Full 12-check cross-stage QA & governance audit."""
        core_ids = {"3.4", "3.5", "3.6"}
        core_passed = all(s.status == "PASSED" for s in executed_stages if s.stage_id in core_ids)
        any_failed = any(s.status == "FAILED" for s in executed_stages)

        qa_report = OperationalQaAuditor().audit_pipeline_run(
            workspace_root=config.workspace_root,
            stages=executed_stages,
            audit_logs=audit_logs,
            label_report=label_report,
            model_artifact=model_artifact,
            calibration_bundle=calibration_bundle,
            sample_runtime_req=sample_runtime_req,
        )
        gates_ok = core_passed and not any_failed and qa_report.overall_qa_passed

        audit_logs.append(
            self._audit_entry(
                config.run_id,
                "3.11",
                "CROSS_STAGE_QUALITY_AND_GOVERNANCE_GATE",
                level="INFO" if gates_ok else "ERROR",
                context={
                    "core_stages_34_to_36_passed": core_passed,
                    "qa_checks_passed": qa_report.checks_passed,
                    "qa_checks_failed": qa_report.checks_failed,
                    "restricted_bulk_imd_ops": "BLOCKED:C5_OPEN",
                    "phase4_db_ui_deployment": "BLOCKED:PHASE_4_PLUS",
                    "excluded_c1_c2_c3_variants": "NOT_APPLICABLE",
                },
            )
        )
        return (
            StageValidationResult(
                stage_id="3.11",
                stage_name="Cross-Stage Quality/Audit Gates & Restricted Governance Enforcement",
                workability="BLOCKED",
                status="PASSED" if gates_ok else "FAILED",
                checks_passed=[c.check_id for c in qa_report.checks if c.status == "PASSED"],
                metrics={
                    "cross_stage_quality_gate": "PASSED" if gates_ok else "FAILED",
                    "qa_checks_passed": qa_report.checks_passed,
                    "qa_checks_blocked_expected": qa_report.checks_blocked_expected,
                    "qa_checks_failed": qa_report.checks_failed,
                    "restricted_bulk_imd_ops": "BLOCKED:C5_OPEN",
                    "phase4_db_ui_deployment": "BLOCKED:PHASE_4_PLUS",
                    "excluded_c1_c2_c3_variants": "NOT_APPLICABLE",
                },
                blocked_reason=(
                    "Restricted multi-year IMD bulk operations (C5_OPEN) and DB/UI/deployment (Phase 4+) remain BLOCKED; "
                    "excluded C1/C2/C3 scope variants remain NOT_APPLICABLE."
                ),
                error_code=None if gates_ok else "CROSS_STAGE_GATE_FAILED",
                error_message=None if gates_ok else "One or more upstream or QA checks failed.",
                config_digest=config_digest,
            ),
            qa_report.model_dump(mode="json"),
        )

    def run(
        self,
        config: PipelineRunConfig,
        inputs: Phase3ReplayInputs | None = None,
    ) -> PipelineExecutionAudit:
        """Execute connected Phase 3 pipeline cleanly with fail-closed validation and audit output."""
        started = dt.datetime.now(dt.timezone.utc)
        cfg_digest = compute_config_digest(config.model_dump(mode="json"))
        audit_logs: list[AuditLogEntry] = [
            self._audit_entry(config.run_id, "3.0", "PIPELINE_RUN_STARTED", context={"lead_day": config.lead_day})
        ]

        s34 = self._run_stage_34(config, cfg_digest, inputs, audit_logs)

        if inputs is None:
            s35 = Stage35NormalizationOutput(
                validation=StageValidationResult(
                    stage_id="3.5",
                    stage_name="Temporal Alignment & Spatial Normalization",
                    workability="WORKABLE_WITH_LIMITATIONS",
                    status="FAILED",
                    error_code="MISSING_REPLAY_INPUTS",
                    error_message="Stage 3.5 requires Phase3ReplayInputs step lattice payload.",
                    config_digest=cfg_digest,
                )
            )
            s36 = Stage36CausalOutput(
                validation=StageValidationResult(
                    stage_id="3.6",
                    stage_name="Causal Features & Anti-Leakage Verification",
                    workability="PREPARATION_ONLY",
                    status="FAILED",
                    error_code="UPSTREAM_STAGE_35_FAILED",
                    error_message="Stage 3.6 halted because Stage 3.5 did not receive replay inputs.",
                    config_digest=cfg_digest,
                )
            )
        else:
            s35, _ = self._run_stage_35(config, cfg_digest, s34, inputs, audit_logs)
            s36 = self._run_stage_36(config, cfg_digest, s35, inputs, audit_logs)

        (
            stages_37_310,
            s37_q,
            s38_rep,
            s39_rep,
            s310_sample,
            lbl_rep_obj,
            mdl_art_obj,
            cal_bun_obj,
            sample_rt_req,
        ) = self._run_stages_37_to_310(config, cfg_digest, s35, s36, inputs, audit_logs)

        all_stages = [s34.validation, s35.validation, s36.validation, *stages_37_310]
        s311, qa_dict = self._run_stage_311(
            config,
            cfg_digest,
            all_stages,
            audit_logs,
            label_report=lbl_rep_obj,
            model_artifact=mdl_art_obj,
            calibration_bundle=cal_bun_obj,
            sample_runtime_req=sample_rt_req,
        )
        all_stages.append(s311)

        overall_status = "COMPLETED_WITH_GATED_HALTS" if s311.status == "PASSED" else "FAILED"
        provenance_chain = [s34.provenance] if s34.provenance is not None else []
        artifacts_written: list[str] = []

        audit = PipelineExecutionAudit(
            run_id=config.run_id,
            overall_status=overall_status,  # type: ignore[arg-type]
            config_digest=cfg_digest,
            started_utc=started,
            completed_utc=dt.datetime.now(dt.timezone.utc),
            stages=all_stages,
            stage_34=s34,
            stage_35=s35,
            stage_36=s36,
            stage_37_quality=s37_q,
            stage_38_report=s38_rep,
            stage_39_report=s39_rep,
            stage_310_sample_response=s310_sample,
            qa_report=qa_dict,
            provenance_chain=provenance_chain,
            audit_logs=audit_logs,
            artifacts_written=artifacts_written,
        )

        if config.emit_audit_json:
            layout = DataDirectoryLayout(workspace_root=config.workspace_root)
            layout.ensure_directories()
            assert layout.reports_dir is not None
            report_path = layout.reports_dir / f"phase3_audit_{config.run_id}.json"
            artifacts_written.append(str(report_path))
            audit.artifacts_written = artifacts_written
            report_path.write_text(audit.to_json(), encoding="utf-8")

        return audit


def build_synthetic_replay_inputs(
    issue_time_utc: dt.datetime,
    lead_day: int,
    *,
    constant_precip_per_step_mm: float = 1.5,
) -> Phase3ReplayInputs:
    """Create a deterministic, grid-aligned synthetic 5-member GEFS step fixture for CLI/smoke verification."""
    glats_desc = np.round(90.0 - np.arange(721, dtype=np.float64) * 0.25, 6)
    glons_asc = np.round(np.arange(1440, dtype=np.float64) * 0.25, 6)
    ilats_asc = np.round(6.5 + np.arange(APPROVED_IMD_SHAPE[0], dtype=np.float64) * 0.25, 6)
    ilons_asc = np.round(66.5 + np.arange(APPROVED_IMD_SHAPE[1], dtype=np.float64) * 0.25, 6)

    s0 = 24 * (lead_day - 1)
    step_keys = [(s0, s0 + 3), (s0, s0 + 6), (s0 + 6, s0 + 12), (s0 + 12, s0 + 18), (s0 + 18, s0 + 24), (s0 + 24, s0 + 27)]
    member_steps: dict[str, dict[tuple[int, int], np.ndarray]] = {}
    shape = (glats_desc.shape[0], glons_asc.shape[0])

    for m_idx, member in enumerate(APPROVED_C1_MEMBERS):
        offset = 0.2 * m_idx
        steps: dict[tuple[int, int], np.ndarray] = {}
        for key in step_keys:
            val = constant_precip_per_step_mm + offset
            if key == (s0, s0 + 6):
                val = (constant_precip_per_step_mm + offset) * 2.0
            steps[key] = np.full(shape, val, dtype=np.float64)
        member_steps[member] = steps

    mask = np.zeros(APPROVED_IMD_SHAPE, dtype=bool)
    mask[20:90, 20:91] = True  # 70 * 71 = 4970 valid synthetic cells inside India bounding box
    mask[20, 20:26] = False  # exact 4964 valid cells matching C3 reference mask cardinality

    return Phase3ReplayInputs(
        member_step_fields=member_steps,
        gefs_lats_desc=glats_desc,
        gefs_lons_asc=glons_asc,
        imd_lats_asc=ilats_asc,
        imd_lons_asc=ilons_asc,
        valid_mask_2d=mask,
        reference_mask_2d=mask.copy(),
        feature_available_utc=issue_time_utc,
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CASTGUARD Phase 3 End-to-End Pipeline Orchestrator")
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument("--run-id", default="cli_phase3_replay")
    parser.add_argument("--issue-utc", default="2019-07-08T00:00:00Z")
    parser.add_argument("--lead-day", type=int, default=3)
    parser.add_argument("--fixture-replay", action="store_true", help="Run synthetic grid-aligned fixture replay (zero network/IMD IO).")
    parser.add_argument("--no-write-audit", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    issue_ts = dt.datetime.fromisoformat(args.issue_utc.replace("Z", "+00:00"))
    config = PipelineRunConfig(
        run_id=args.run_id,
        workspace_root=args.workspace_root.resolve(),
        issue_time_utc=issue_ts,
        lead_day=args.lead_day,
        allow_synthetic_fixture=args.fixture_replay,
        emit_audit_json=not args.no_write_audit,
    )
    payload = build_synthetic_replay_inputs(issue_ts, args.lead_day) if args.fixture_replay else None
    audit = Phase3PipelineOrchestrator().run(config, payload)
    print(audit.to_json())
    return 0 if audit.overall_status == "COMPLETED_WITH_GATED_HALTS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
