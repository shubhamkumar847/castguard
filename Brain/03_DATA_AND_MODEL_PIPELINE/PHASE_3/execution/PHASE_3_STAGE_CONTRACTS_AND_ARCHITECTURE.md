# CASTGUARD Phase 3 — Standardized Stage Contracts & Architecture (`3.4`–`3.11`)

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Architecture Diagram:** [CASTGUARD_PHASE3_END_TO_END_PIPELINE.md](file:///D:/Jalpaiguri%20Hackathon/Brain/03_DATA_AND_MODEL_PIPELINE/PHASE_3/execution/CASTGUARD_PHASE3_END_TO_END_PIPELINE.md)  
**Core Code Package:** [backend/pipelines/](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/__init__.py)  
**Shared Foundation Modules (`3.1`–`3.3`):** [contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py), [validators.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/validators.py), [adapters.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/adapters.py)

---

## Stage 3.4 — Data Ingestion Adapters & Integrity (`PREPARATION_ONLY`)

- **Input contract:** `PipelineRunConfig` (`product`, `issue_time_utc`, `lead_day`, `members`, `attempt_live_imd_ingestion`) plus optional `DatasetManifest` and `manifest_base_dir` in `Phase3ReplayInputs`.
- **Output contract:** `Stage34IngestionOutput` containing `StageValidationResult`, `ProvenanceRecord`, deterministic `planned_urls`, `verified_file_count`, `verified_total_bytes`, `source_manifest_sha256`, and `imd_access_mode`.
- **Processing logic:** Validates `C1` (`GEFSv12_reforecast`, `2000–2019`, `00:00:00 UTC`, exact 5 members `c00, p01..p04`) and `C2` (`lead_day` in `1..9`), builds deterministic NOAA S3 URL/path plan via `GEFSv12ReforecastAdapter.build_download_plan`, verifies optional `DatasetManifest` bytes and SHA-256 via `verify_manifest_files`, and enforces `GuardedImdVerificationStub(c5_cleared=False)`.
- **Scientific assumptions:** Reforecast archive keys follow NOAA AWS S3 `GEFSv12/reforecast/YYYY/YYYYMMDD00/<member>/Days:1-10/apcp_sfc_<init>_<member>.grib2{.idx}`; no 31-member Operational GEFS mixing occurs.
- **Validation rules:** Exact `C1` product/year/00Z/member check, `1 <= lead_day <= 9`, exact file byte count & SHA-256 match, no `..` path traversal in `ManifestEntry.local_rel_path`, `c5_cleared == False` blocks live IMD access.
- **Failure behavior:** Emits `StageValidationResult(status="FAILED")` with `error_code` (`ContractValidationError`, `C5_OPEN_BLOCKED`, `FileNotFoundError`) and halts Stage `3.5`/`3.6`.
- **Tests:** `test_gefs_download_plan_deterministic_and_manifest_roundtrip`, `test_manifest_verification_detects_tampering_and_c5_blocks_live_imd`, `test_end_to_end_corrupt_manifest_halts_downstream_stages`, `test_readonly_phase0_idx_manifest_verification_if_present`.
- **Provenance and audit records:** Emits `ProvenanceRecord` stamped with `checksum_sha256`, `processing_config_hash`, and `STAGE_34_PASSED`/`STAGE_34_FAILED` in `AuditLogEntry`.
- **Dependencies and approval gates:** `C1` (`APPROVED`), `C2` (`APPROVED`), Stages `3.1`–`3.3`; live IMD bulk download awaits **`C5` (`OPEN`)**.

---

## Stage 3.5 — Temporal Alignment & Spatial Normalization (`WORKABLE_WITH_LIMITATIONS`)

- **Input contract:** `Stage34IngestionOutput` (`status == "PASSED"`), `member_step_fields` for all 5 members across exact segment tuples, `gefs_lats_desc`, `gefs_lons_asc`, `imd_lats_asc`, `imd_lons_asc`, optional `valid_mask_2d` and `reference_mask_2d`.
- **Output contract:** `Stage35NormalizationOutput` containing `StageValidationResult`, `NormalizedEventRecord` (`AUD-012` header), `DataQualitySummary`, `spatial_metadata`, optional `mask_drift_report`, `valid_cell_records_count`, and bounded `sample_cell_records` (`CausalForecastCellRecord`).
- **Processing logic:** Validates `expected_03utc_window` via `validate_temporal_matching`, de-accumulates `[03:00 UTC D+k-1, 03:00 UTC D+k)` losslessly per member via `deaccumulate_03utc_window` (applying GRIB2 quantization clamp inside `[-0.15, 0)` mm), extracts `129 × 135` Indian mainland lattice without interpolation via `extract_india_subgrid`, and audits mask drift via `compare_spatial_mask_drift`.
- **Scientific assumptions:** IMD rainfall daily files measure `[03:00 UTC D-1, 03:00 UTC D)` (`08:30–08:30 IST`); GEFS steps follow mixed `0–3`/`0–6` + 6-hourly accumulation structure. Multi-year `2000–2019` IMD mask invariance is NOT assumed unconditionally and is explicitly tracked via `compare_spatial_mask_drift`.
- **Validation rules:** Exact `03:00–03:00 UTC` bounds, zero NaNs, no negative step diff below `-0.15 mm`, exact `0.25°` (`129 × 135`) coordinate alignment (`max_err <= 1e-6`), and all 5 members present.
- **Failure behavior:** Upstream Stage `3.4` failure emits `UPSTREAM_STAGE_34_FAILED`; local temporal/spatial/quantization failure emits `StageValidationResult(status="FAILED")` and blocks Stage `3.6`.
- **Tests:** `test_lossless_03z_deaccumulation_clamps_small_negatives_and_rejects_large`, `test_india_subgrid_extraction_and_mask_drift_audit`, `test_end_to_end_pipeline_happy_path_with_gated_halts`.
- **Provenance and audit records:** Binds `NormalizedEventRecord.source_manifest_sha256` to Stage `3.4` hash; records clamp counts and valid cell count in `DataQualitySummary` and sanitized `STAGE_35_*` log entry.
- **Dependencies and approval gates:** Stage `3.4`, `C1`–`C3` (`APPROVED`); full `2000–2019` IMD mask sweep and live storage await **`C5` (`OPEN`)**.

---

## Stage 3.6 — Causal `t <= t0` Feature Interface & Anti-Leakage (`PREPARATION_ONLY`)

- **Input contract:** `Stage35NormalizationOutput` (`status == "PASSED"`), `feature_available_utc`, `extra_metadata_keys`, and validated `CausalForecastCellRecord`s.
- **Output contract:** `Stage36CausalOutput` containing `StageValidationResult`, `evaluated_cells`, `sample_feature_vectors` (`CausalFeatureVector` dicts), and `leakage_fields_checked`.
- **Processing logic:** Enforces `validate_issue_time_causality` (`t_avail <= t0`) and scans metadata keys against `FORBIDDEN_FUTURE_OR_TARGET_FIELDS`, then computes deterministic 5-member causal statistics (`fcst_c00_mm`, `fcst_ens_mean_mm`, `fcst_ens_std_mm` (`ddof=1`), `fcst_ens_min_mm`, `fcst_ens_max_mm`, `fcst_ens_iqr_mm`) via `compute_causal_ensemble_features`.
- **Scientific assumptions:** Issue-time inference has strictly zero access to verifying observations (`obs_imd_mm`), post-issue error metrics, or future leads.
- **Validation rules:** Strict `feature_available_utc <= issue_time_utc`, zero forbidden target/obs keys, finite non-negative precipitation values, exact 5 `C1` members.
- **Failure behavior:** Upstream Stage `3.5` failure emits `UPSTREAM_STAGE_35_FAILED`; post-`t0` timestamp or leakage column emits `ContractValidationError` (`ISSUE_TIME_CAUSALITY_*`) and fails Stage `3.11`.
- **Tests:** `test_causal_feature_extraction_and_anti_leakage_rejection`, `test_end_to_end_causality_and_horizon_violations_fail_closed`.
- **Provenance and audit records:** Logs evaluated sample count and checked forbidden-field inventory in `Stage36CausalOutput` and `STAGE_36_*` audit entry.
- **Dependencies and approval gates:** Stage `3.5`, `C1`–`C3` (`APPROVED`); full multi-year production feature matrix awaits Stage `3.5` store (`C5`).

---

## Stage 3.7 — Supervised Bust Labeling (`Y` & Frozen `tau`) (`BLOCKED`)

- **Input contract:** Paired forecast fields (`Stage 3.6`/`3.5`) and approved verification observations plus approved target formulation (`T1`/`T2`/`T3`) and `tau`.
- **Output contract:** `StageValidationResult(status="BLOCKED")` (or `FAILED` with `C4_OPEN_BLOCKED` if caller attempts bypass).
- **Processing logic:** Invokes `compute_bust_labels_guarded` fail-closed gate; no numeric `tau` or production `Y` labels are computed.
- **Scientific assumptions:** Label definition and `tau` must remain exogenous to issue-time features (`2.4`, `2.5`).
- **Validation rules:** Must fail closed while `C4` is `OPEN`; must reject invented thresholds.
- **Failure behavior:** Raises `BlockedDecisionError("C4_OPEN")`; orchestrator catches cleanly during normal gated runs (`BLOCKED`) or fails (`C4_OPEN_BLOCKED`) if `attempt_bust_labeling=True`.
- **Tests:** `test_bust_labeler_is_strictly_blocked_while_c4_open`, `test_end_to_end_live_imd_and_c4_bust_labeling_fail_closed`.
- **Provenance and audit records:** `STAGE_37_GATE_ENFORCED` entry recorded in `PipelineExecutionAudit`.
- **Dependencies and approval gates:** **`C4` (`OPEN`)**, Stage `3.5`.

---

## Stage 3.8 — LightGBM Training & Chronological Evaluation (`BLOCKED`)

- **Input contract:** Stage `3.6` causal features + Stage `3.7` approved labels + chronological splits (`2000–2019` with `>= 9`-day purge gaps).
- **Output contract:** `StageValidationResult(status="BLOCKED", blocked_reason="C4_OPEN, C5_OPEN, UPSTREAM_3.7_BLOCKED")`.
- **Processing logic:** Gated off in `Phase3PipelineOrchestrator._evaluate_gated_stages_37_to_310`. No LightGBM models are trained and `lightgbm` is not installed.
- **Scientific assumptions:** Chronological evaluation requires purge gaps `>= 9` days matching `C2` Lead 1–9 horizon to avoid overlapping verification windows (`2.3`).
- **Validation rules:** Zero leakage across splits; `P(BUST)` calibration/skill cannot be claimed pre-training.
- **Failure behavior:** Remains strictly `BLOCKED`.
- **Tests:** Asserted `BLOCKED` in `test_end_to_end_pipeline_happy_path_with_gated_halts`.
- **Provenance and audit records:** Recorded in `PipelineExecutionAudit.stages`.
- **Dependencies and approval gates:** **`C4` (`OPEN`)**, **`C5` (`OPEN`)**, Stage `3.6`, Stage `3.7`.

---

## Stage 3.9 — Probability Calibration & OOD/`ABSTAIN` Cutoffs (`BLOCKED`)

- **Input contract:** Raw `P(BUST)` predictions & validation splits from Stage `3.8`.
- **Output contract:** `StageValidationResult(status="BLOCKED", blocked_reason="C4_OPEN, C5_OPEN, UPSTREAM_3.8_BLOCKED")`.
- **Processing logic:** Gated off until Stage `3.8` produces out-of-sample predictions; provisional `theta_caution` / OOD thresholds remain uncalibrated (`2.6`, `2.7`).
- **Scientific assumptions:** `P(BUST)` is bust probability, NEVER flood probability; `TRUST` renders `"NO ELEVATED BUST SIGNAL"`, never a safety guarantee.
- **Validation rules:** Brier/BSS/ECE/PR-AUC protocol enforced once unblocked.
- **Failure behavior:** Fail-closed default (`ABSTAIN`) in runtime design (`2.7`); `BLOCKED` in pipeline orchestrator.
- **Tests:** Asserted `BLOCKED` in `test_end_to_end_pipeline_happy_path_with_gated_halts`.
- **Provenance and audit records:** Recorded in `PipelineExecutionAudit.stages`.
- **Dependencies and approval gates:** **`C4` (`OPEN`)**, **`C5` (`OPEN`)**, Stage `3.8`.

---

## Stage 3.10 — Runtime Scoring & `/replay/*`, `/metadata/contract` Endpoints (`BLOCKED`)

- **Input contract:** Approved calibrated model bundle (`3.9`) integrated behind Phase 1 `backend/app/` port boundaries (`2.10`).
- **Output contract:** `StageValidationResult(status="BLOCKED", blocked_reason="C4_OPEN, C5_OPEN, UPSTREAM_3.9_BLOCKED")`.
- **Processing logic:** Gated off; Phase 1 FastAPI `/api/v1/health` skeleton remains preserved and undisturbed.
- **Scientific assumptions:** Inference plane remains decoupled from offline training plane (`2.10`).
- **Validation rules:** Runtime scoring endpoints reject non-causal fields and display mandatory non-flood safety banner (`2.7`).
- **Failure behavior:** Remains `BLOCKED`; no stubbed fake `P(BUST)` values served.
- **Tests:** Phase 1 `20/20` tests verify existing FastAPI foundation; orchestrator tests assert Stage `3.10` `BLOCKED`.
- **Provenance and audit records:** Recorded in `PipelineExecutionAudit.stages`.
- **Dependencies and approval gates:** **`C4` (`OPEN`)**, **`C5` (`OPEN`)**, Stage `3.8`, Stage `3.9`.

---

## Stage 3.11 — Cross-Stage Quality/Audit Gates, Restricted IMD Ops (`BLOCKED`) & Excluded Scope (`NOT_APPLICABLE`)

- **Input contract:** `StageValidationResult` list for `3.4`–`3.10`, `provenance_chain`, and sanitized `audit_logs`.
- **Output contract:** `StageValidationResult(stage_id="3.11", workability="BLOCKED", status="PASSED"|"FAILED")` + persisted `PipelineExecutionAudit` JSON (`data/reports/phase3_audit_<run_id>.json`).
- **Processing logic:** Preserves roadmap classification (`BLOCKED` for restricted multi-year IMD bulk ops + Phase 4+ DB/UI/deployment; `NOT_APPLICABLE` for excluded `C1` 31-member/`2020+`, `C2` Day 10–16/`0.50°`, `C3` transboundary/IMERG variants) while actively executing cross-stage quality gating, provenance verification, log sanitization (`sanitize_restricted_log_context`), and JSON audit persistence across Stages `3.4`–`3.10`.
- **Scientific assumptions:** Reproducibility requires deterministic `config_digest` + provenance lineage without leaking raw IMD cell values or credentials.
- **Validation rules:** Fails unless `3.4`, `3.5`, and `3.6` all report `PASSED` and zero stages report `FAILED`.
- **Failure behavior:** Emits `status="FAILED"`, `error_code="CROSS_STAGE_GATE_FAILED"`, and marks `PipelineExecutionAudit.overall_status = "FAILED"`.
- **Tests:** Verified across all 6 end-to-end tests in [test_end_to_end_pipeline.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_end_to_end_pipeline.py) plus CLI replay smoke test.
- **Provenance and audit records:** Emits `CROSS_STAGE_QUALITY_AND_GOVERNANCE_GATE` log entry and writes `phase3_audit_<run_id>.json`.
- **Dependencies and approval gates:** Upstream Stages `3.4`–`3.10`; unblocking restricted IMD bulk ops requires **`C5` (`OPEN`)**; DB/UI/cloud require Phase 4+ authorization.
