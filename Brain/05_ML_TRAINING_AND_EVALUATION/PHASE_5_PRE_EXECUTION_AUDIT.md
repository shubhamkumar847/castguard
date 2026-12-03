# CASTGUARD — Phase 5 Pre-Execution Audit (`5.1`–`5.10`)

**Date:** `2026-12-03`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Canonical Brain Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)  
**Regression Baseline Audited:** `88/88` pytest pass (`23` Phase 0 + `20` Phase 1 + `31` Phase 3 + `14` Phase 4); `pip check` `rc=0`.

---

## 1. Current Architecture & Existing Reusable Modules

- **Phase 3 Foundations (`backend/pipelines/`):**
  - [contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py): Approved `C1–C3` constants, `BlockedDecisionError`, `ContractValidationError`, `compute_config_digest()`.
  - [training.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/training.py): `split_chronological_by_event(purge_gap_days>=9)`, `evaluate_predictions()`, `ModelMetricsSummary`, `TrainedModelArtifact`, `predict_from_booster_str()`.
  - [calibration.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/calibration.py): `CalibrationAndOodEngine`, `compute_ece_and_bins()`, `apply_calibration_map()`, `CalibrationArtifactBundle`.
- **Phase 4 Part 1 (`backend/phase4_target/`) & Handoff:**
  - Version identifiers pinned cleanly in [PHASE_4_PART_1_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_1_HANDOFF_MANIFEST.json) (`4.1_target_spec_v1`, `4.2_error_engine_v1`, `4.3_threshold_config_v1`, `4.4_label_schema_v1`, **`c4_approved_by_owner: false`**, **`tau_mm: null`**).
- **Phase 4 Part 2 (`backend/phase4_features/`) & Handoff:**
  - Authoritative 28-field contract in [feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.py) (`4.7_feature_schema_v1`) and [PHASE_4_PART_2_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_2_HANDOFF_MANIFEST.json) (`18` `model_input` predictors, `10` `quality_metadata` indicators, strict anti-leakage `leakage_guard.py`, `PHASE3_CAUSAL_V1_COLUMNS` projection).
- **Existing `backend/model_training/` Assets (Preserved Untouched):**
  - `scripts/`: `inspect_phase0_samples.py`, `check_time_alignment.py`, `check_spatial_alignment.py`, `generate_matched_samples.py`.
  - `tests/`: `23` Phase 0 pytest cases. Zero Phase 5 training modules exist inside `backend/model_training/` prior to this audit.

---

## 2. Actual Data Inventory & Governance Inspection (`2.3`)

- **Forecast & Observation Samples Physically Present:**
  - Inspected [matched_samples_dq_summary.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/matched_samples_dq_summary.json): `59,568` matched grid-cell rows comprising **`12` forecast events** (`3` consecutive initialization dates `2019070800`, `2019070900`, `2019071000` × `4` lead days `1–4` × `4,964` Indian mainland `0.25°` cells) from **one single July 2019 monsoon spell**.
  - Upstream `.idx` verification confirms `5` approved core members (`c00`, `p01..p04`) across Leads `1–9`; `2000–2018` raw IMD NetCDFs and `2000–2019` bulk GEFSv12 archives are **NOT present** locally.
  - Historical cycle stability (`4.12`) archives are unavailable beyond that 3-day 2019 sample (`cycle_comparison_available=False` when absent).
- **Label & Governance Status:**
  - **`0` production BUST labels exist** because **`C4` is `OPEN`** (no approved target formulation `T1`/`T2`/`T3` or numeric $\tau$).
  - **`C5` is `OPEN`** (restricted multi-year IMD acquisition & derived storage unapproved).
  - Phase 0 `12`-event spell is **insufficient and correlated** (`maxspan = 3` days < single `9`-day purge gap!), so real-world chronological train/validation/test training **cannot scientifically proceed**.

---

## 3. Exact Work That Proceeds vs. Remains Gated (`Readiness Assessment`)

| Workstream | Can Proceed Now? | Governance & Technical Scope |
|---|---|---|
| **Independent Framework (`5.1–5.10`)** | **YES (`PREPARATION / IMPLEMENTED_WITH_LIMITATIONS`)** | Build genuine `splitting.py` (`PROPOSED` split policy flagged pending approval + `>= 9`-day purge & event grouping), `baselines/historical.py`, `baselines/spread_only.py`, `lightgbm_trainer.py` (`configs/lightgbm_config.yaml` marked `PROPOSED`), `comparison.py`, `calibration.py`, `metrics.py`, `calibration_review.py` (`reliability_diagram.png`, `calibration_bins.csv`, `calibration_metrics.json`), `artifact_packager.py`, `versioning.py` cleanly reusing `4.7_feature_schema_v1` (`18` predictors) and Phase 3/4 contracts. |
| **Software Validation Tests** | **YES (Synthetic Fixtures Only)** | Verify determinism, SHA-256 integrity, anti-leakage, identical test-set enforcement, edge cases (zero-pos/neg/single-class), explicitly labeled `is_synthetic_non_production=True` & `SCIENTIFIC_SKILL_CLAIMED=False`. |
| **Production Training, Real Baseline Fitting, Calibrated Probabilities & Skill Claims** | **NO (`BLOCKED`)** | Strictly gated fail-closed (`BlockedDecisionError`) until **`C4` (`OPEN`)**, **`C5` (`OPEN`)**, multi-year `2000–2019` ingestion, and Project Owner split approval are completed. |
