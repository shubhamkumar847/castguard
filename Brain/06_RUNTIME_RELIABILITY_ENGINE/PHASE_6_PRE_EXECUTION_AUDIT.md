# CASTGUARD Phase 6 — Mandatory Pre-Execution Audit

**Audit Date:** `2026-12-03`  
**Phase:** `6` (Sub-phases `6.1–6.12` — Runtime Reliability Decision Engine)  
**Canonical Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)  
**Audit Verdict:** Safe to implement modular `backend/runtime/` engine and connect cleanly to existing `/api/v1/reliability/*` routes while keeping production scored states fail-closed `ABSTAIN` until `C4`, `C5`, `P5-SPLIT-POLICY`, `P5-LGBM-CFG`, and `P6-THRESHOLD-POLICY` receive explicit Project Owner sign-off.

---

## 1. Existing Runtime Architecture & Request Flow

- **API Entry Point ([main.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py)):** FastAPI app configured via `Settings` ([config.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/config.py)), loads startup artifact state into `app.state.artifact_state`, attaches correlation-ID middleware, registers sanitized exception handlers, and mounts `/api/v1` routes.
- **Reliability Router ([reliability.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/reliability.py)):** Exposes `POST /api/v1/reliability/score`, `GET /api/v1/reliability/readiness`, and `GET /api/v1/metadata/contract`.
- **Service Layer ([reliability_service.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/services/reliability_service.py)):** Validates `ReliabilityScoreRequest` (Phase 3 Pydantic schema), builds 7-column Phase 3 `CausalFeatureVector` (`FEATURE_COLUMNS`), verifies Stage 3.8/3.9 artifacts if configured, enforces `c4_approved and c5_approved` gate (else `ABSTAIN`), and returns `ReliabilityScoreResponse`.

## 2. Phase 5 Offline ML & Packaging Outputs Audited

- **Feature Schema Contract ([feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.py)):** Version `4.7_feature_schema_v1` defines **`28` ordered fields** = **`19` `role="model_input"` predictors** + **`9` `role="quality_metadata"` indicators**.
- **Phase 5 Pipeline (`backend/model_training/`):** Implemented `5.1–5.10` (`splitting.py`, `historical.py`, `spread_only.py`, `lightgbm_trainer.py`, `comparison.py`, `calibration.py`, `metrics.py`, `calibration_review.py`, `artifact_packager.py`, `versioning.py`), producing deterministic JSON artifacts, pure-Python PNG reliability diagrams, SHA-256 checksums, and append-only `ImmutableModelRegistry`.
- **Synthetic Validation Artifacts (`data/reports/phase5_synthetic_validation/`):** Bundle `synth_validation_v0_1_0` (`package_sha256: 7e4d5c926e62292c6e2c4a4b8e527b70791b91b0b8450a297b8d1134266c9165`) and registry tag `v0.1.0-synth` (`PROPOSED_SYNTHETIC`, `is_synthetic_non_production: true`, `SCIENTIFIC_SKILL_CLAIMED: false`). Zero scientific skill or calibration readiness is claimed from synthetic tests.

## 3. Reusable Components Identified (Zero Duplication Plan)

| Component | Module | Reused In Phase 6 For |
| :--- | :--- | :--- |
| Scope constants & exceptions | [contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py) | Approved C1/C2/C3 bounds (`GEFSv12_reforecast`, 2000–2019, `00Z`, 5 members, Leads 1–9, 0.25° India `129×135` / `4,964` cells), `ContractValidationError`, `BlockedDecisionError` |
| Temporal & causality guards | [validators.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/validators.py) | `validate_forecast_product_identity`, `validate_lead_day`, `validate_temporal_matching`, `validate_issue_time_causality`, `FORBIDDEN_FUTURE_OR_TARGET_FIELDS` |
| Phase 4 Part 2 Feature Engine | [part2_pipeline.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/part2_pipeline.py), [feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.py), [leakage_guard.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/leakage_guard.py) | Authoritative `4.7_feature_schema_v1` construction & nested future leakage prevention |
| Phase 5 Artifact & Registry Loaders | [lightgbm_trainer.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/lightgbm_trainer.py), [calibration.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/calibration.py), [versioning.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/versioning.py) | `LightGBMTrainer.predict_proba`, `CalibratorFitter.transform`, `ImmutableModelRegistry.load_and_verify`, `assert_bundle_compatibility` |
| Existing API & Security Utilities | [reliability.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/reliability.py), [reliability_service.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/services/reliability_service.py), [redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/utils/redaction.py) | Unified API routes without creating a competing reliability endpoint; correlation IDs & secret redaction |

## 4. Missing Phase 6 Capabilities & Reconciliation of Gaps

1. **Structured Non-Crashing Input Quality Engine (`6.1`):** Phase 3 relies primarily on Pydantic `422` errors; programmatic runtime scoring needs structured diagnostic reports (`missing_fields`, `invalid_fields`, `unit_errors`, `timestamp_errors`, `ensemble_errors`, `missingness_summary`, `reason_codes`) and unit/completeness validation yielding fail-closed `ABSTAIN` inside the engine.
2. **Comprehensive Operational Scope Validator (`6.2`):** Explicit authoritative checks for basin ID, cell ID & valid-mask membership (`4,964`-cell selection vs `129×135` bounding lattice), product version, variable (`apcp_sfc`), grid resolution (`0.25°`), ensemble configuration, and temporal range (`2000–2019`), failing closed to `ABSTAIN`.
3. **Unified Phase 5 Bundle Compatibility & Integrity Gate (`6.3`):** `ImmutableModelRegistry` and `assert_bundle_compatibility` are offline; runtime needs unified model + 19-feature schema + target + calibrator + SHA-256 verification blocking synthetic artifacts in production mode.
4. **Phase 5 Inference + Validation-Only Calibration Bridge (`6.4`):** Connect `Phase4Part2Pipeline` -> `LightGBMTrainer.predict_proba` -> `CalibratorFitter.transform` with finite `[0,1]` output checks and mandatory ABSTAIN on missing/uncalibrated predictions.
5. **Versioned Decision Threshold Policy Framework (`6.5`):** Decoupled YAML/JSON policy artifact contract (`P6-THRESHOLD-POLICY`) enforcing validation-only lineage and `POLICY_NOT_APPROVED` fail-closed `ABSTAIN` while `C4=OPEN`.
6. **Clean State Semantics (`6.6–6.8`):** `TRUST` (`"No elevated bust signal"`), `CAUTION`, and `ABSTAIN` (`abstained=True`, `p_bust=None`). *Audit note:* Preserve backward-compatible `decision_label="NO ELEVATED BUST SIGNAL"` on `/api/v1/reliability/score` for Phase 3 regression test compatibility while adding canonical Phase 6 fields (`state`, `abstained`, `label`, `reason_codes`, `explanation`, `evidence`, `policy_*`, etc.).
7. **Centralized Reason-Code Registry (`6.9`):** Machine-readable versioned catalog preventing duplicate/conflicting codes.
8. **Evidence Builder & Grounded Explanations (`6.10`):** Provenance-linked evidence items separating direct inputs, derived features, calibrated outputs, policy interpretation, and limitations.
9. **Service-Boundary Global Response Invariants (`6.11`):** Fail-closed enforcement rejecting `ABSTAIN` with non-null `p_bust`, scored states with `abstained=True`, non-finite/out-of-range probabilities, uncalibrated scored states, or unapproved policy scored states.
10. **Safety & Regression Tests (`6.12`):** Full unit + FastAPI end-to-end tests alongside all `111` existing Phase 0–5 tests.

## 5. Scientific Blockers & Open Approvals (Preserved Unmodified)

- `C4` (`OPEN`): BUST target formulation and threshold $\tau$.
- `C5` (`OPEN`): Multi-year IMD observation ingestion/derived-data storage/redistribution.
- `P5-SPLIT-POLICY` (`PROPOSED`): Phase 5 chronological split policy.
- `P5-LGBM-CFG` (`PROPOSED`): Phase 5 LightGBM training configuration.
- `P6-THRESHOLD-POLICY` (`PROPOSED`): Phase 6 runtime TRUST/CAUTION decision thresholds.
- `AUD-013` (`UNRESOLVED`): Historical legacy planning files remain absent.

## 6. Compatibility & Change Risk Plan

- **Phase 3 API Compatibility:** Existing `POST /api/v1/reliability/score` callers expecting `422` on invalid `ReliabilityScoreRequest` and `decision="ABSTAIN"`/`decision_label="NO ELEVATED BUST SIGNAL"` (`test_runtime_scoring_api.py`) MUST keep working identically, while `/api/v1/reliability/evaluate` (or optional Phase 6 fields on `ReliabilityScoreResponse` + bundle-backed service integration) integrates cleanly through `reliability_service.py`. Let's route through `backend/runtime/` cleanly using optional Phase 6 fields on `ReliabilityScoreResponse` AND a clean Phase 6 evaluation path on the existing `/api/v1/reliability/` router namespace (preserving `POST /api/v1/reliability/score`, `GET /api/v1/reliability/readiness`, `GET /api/v1/metadata/contract` as the single reliability API surface without duplicating competing `/score` endpoints!).
- **Files Planned:** New modular package `backend/runtime/` + `backend/tests/runtime/` + additive non-breaking extensions in `backend/app/core/config.py`, `backend/app/schemas/reliability.py`, `backend/app/services/reliability_service.py`, `backend/app/api/routes/reliability.py`. Zero edits to `backend/model_training/`, `backend/phase4_target/`, `backend/phase4_features/`, or existing Phase 0–5 tests.
