# CASTGUARD — Phase 4 Part 2 Mandatory Pre-Execution Audit

**Date:** `2026-12-03`  
**Authorized Scope:** Phase 4 Part 2 (`4.7–4.15`) Feature Engineering & Validation ONLY  
**Baseline:** `78/78` existing pytest pass (`23` Phase 0 + `20` Phase 1 + `31` Phase 3 + `4` Phase 4 Part 1); `pip check` `rc=0`; `0` Git-tracked datasets.

---

## 1. Part 1 Contract & Handoff Verification

- **Handoff Manifest Verified:** [PHASE_4_PART_1_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_1_HANDOFF_MANIFEST.json) (`handoff_version: "4.6_part1_handoff_v1"`, `handoff_status: "READY_FOR_OWNER_REVIEW_C4_C5_GATED"`).
- **Compatibility Anchor:** `version_manifest.compatible_part2_contract_versions = ["4.7_feature_schema_v1"]`, with `shared_join_keys = ["event_id", "cell_index", "issue_time_utc", "lead_day"]` and `forbidden_feature_fields = ["y_bust", "y_bust_under", "obs_imd_mm", "abs_error_mm", "signed_error_mm"]`.
- **Importability Without Modification:** `backend.phase4_target` (`target_spec`, `error_engine`, `threshold_engine`, `versioning`, `part1_pipeline`) and Phase 3 [contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py), [validators.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/validators.py), [causality.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/causality.py), and [training.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/training.py) import cleanly with zero edits required to Part 1 or Phase 3 contracts.

---

## 2. Reusability & Gap Analysis

### 2.1 Safely Reused Components (Zero Duplication)
- `APPROVED_C1_PRODUCT`, `APPROVED_C1_MEMBERS` (`c00`, `p01..p04`), `APPROVED_C2_LEAD_DAYS` (`1..9`), `APPROVED_C3_RESOLUTION_DEG` (`0.25°`), `ContractValidationError`, `compute_config_digest` from [contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py).
- `validate_forecast_product_identity`, `validate_lead_day`, `validate_temporal_matching`, `validate_issue_time_causality`, `FORBIDDEN_FUTURE_OR_TARGET_FIELDS` from [validators.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/validators.py).
- `CausalFeatureVector` / `FEATURE_SCHEMA_VERSION = "causal_v1"` (`7` core predictors) preserved intact via explicit projection helper `project_to_phase3_causal_v1()` without mutating `backend/pipelines/training.py` or `backend/app/services/reliability_service.py`.

### 2.2 Capability & Data Availability Matrix

| Feature Group | Available With Approved C1–C3 Forecast Inputs? | Dependencies / Limitations Found | Implementation Strategy |
|---|---|---|---|
| **Ensemble Centre (`4.8`)** | **YES** (exact 5 `C1` members; supports missing-member tracking without substituting zero) | Multi-year `2000–2019` bulk GEFSv12 not yet downloaded locally | Implement full centre calculator (`mean`, `median`, `member_count`, `valid_member_count`, `valid_member_fraction`) with explicit minimum-valid rule (`>= 1` vs strict complete flag) |
| **Ensemble Spread (`4.9`)** | **YES** | Avoid conflating dispersion with calibrated error/reliability | Implement `std (ddof=1)`, `iqr (q75 - q25, linear)`, `q25`, `q75`, `q90`, `min`, `max`, `range` |
| **Ensemble Agreement (`4.10`)** | **YES** *(threshold-free pairwise dispersion & spread-to-mean CV + explicit documented threshold exceedance ONLY when caller passes non-invented reference)* | **MUST NOT invent arbitrary rainfall thresholds (`mm/day`)** | Implement distribution-free pairwise mean abs diff (`gini_mean_diff`), normalized `cv` (`std / mean` where `mean > 0`, `None` when dry `mean == 0`), sign/zero agreement (`fraction_dry_zero`), AND strictly parameterized `reference_threshold_mm: float | None` rejecting undefined threshold ops |
| **Lead Time (`4.11`)** | **YES** | Days `1–9` (`003–219 h` window end) only | Exact lead-day + lead-window-end hour (`24*k + 3`), consistent across train & inference |
| **Cycle Stability (`4.12`)** | **PARTIAL / INTERFACE READY** (`2000–2019` multi-cycle archives absent except 3 July 2019 sample days) | Cannot verify real historical cycle availability timestamps without ingestion manifests | Build real schema + `prior_cycle_available_utc <= t0` strict causal gate + explicit `cycle_comparison_available=False` (`None` deltas — NEVER `0.0`) when absent |
| **Missingness & Quality (`4.13`)** | **YES** | Missing must never become `0.0`; invalid != missing | Explicit `missing_member_count`, `invalid_value_count`, `valid_member_count`, `spatial_valid`, `temporal_aligned`, `source_quality_ok`, `feature_status` separated cleanly from numeric inputs |
| **Leakage Guard (`4.14`)** | **YES** | Nested dict/metadata leaks + future cycle/obs timestamps | Centralized deep recursive scanner + timestamp causality verifier extending `FORBIDDEN_FUTURE_OR_TARGET_FIELDS` & Part 1 `forbidden_feature_fields` |
| **Production Labels / Bulk IMD Verification** | **NO (`C4`/`C5` OPEN)** | Real-world predictive evaluation remains blocked | Enforce fail-closed C4/C5 boundaries; test Part 1 compatibility via schemas, join keys & synthetic unit tests only |

---

## 3. Proposed Package Architecture (`backend/phase4_features/`)

- Step 1 (`4.7`): [feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.py) & `backend/phase4_features/feature_schema.json`
- Step 2 (`4.8–4.14`): `ensemble_centre.py`, `ensemble_spread.py`, `ensemble_agreement.py`, `lead_time.py`, `cycle_stability.py`, `data_quality.py`, `leakage_guard.py`
- Step 3 (`4.15`): `feature_validator.py`, `part2_pipeline.py`, `__init__.py`
- Automated Tests (`backend/tests/phase4/`): dedicated suites matching Section 8 for every subphase `4.7–4.15`.
