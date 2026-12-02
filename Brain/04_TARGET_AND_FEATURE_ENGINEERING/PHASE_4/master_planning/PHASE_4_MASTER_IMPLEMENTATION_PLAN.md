# CASTGUARD — Phase 4 Master Implementation Plan & Pre-Execution Assessment

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Phase:** Phase 4 — Target & Label Engineering (`Part 1: 4.1–4.6`) + Feature Engineering & Validation (`Part 2: 4.7–4.15`)  
**Execution Date:** `2026-12-03`  
**Current Execution Stage:** **Pre-Execution Audit + Part 1 (`4.1–4.6`) ONLY** *(Part 2 `4.7–4.15` must wait for explicit Project Owner review and approval of Part 1 handoff).*

---

## 1. Phase 4 Pre-Execution Assessment (Mandatory Audit Findings)

### 1.1 Workspace Scan & Historical Scope Note (`AUD-013`)
- Zero pre-existing `*PHASE_4*` artifacts exist in `D:\Jalpaiguri Hackathon`. Note that prior to this prompt, "Phase 4+" in `backend_brain.md` referred broadly to deferred UI/DB/cloud hardening under missing legacy roadmaps (`AUD-013`). This blueprint explicitly scopes **Phase 4 (`4.1–4.15`)** strictly to **Part 1 (Target & Label Engineering: `4.1–4.6`)** and **Part 2 (Feature Engineering & Validation: `4.7–4.15`)**, keeping DB/UI/cloud hardening deferred outside Phase 4.

### 1.2 Existing Reusable Components (No Duplication)
- **[contracts.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/contracts.py):** Approved `C1–C3` constants (`GEFSv12_reforecast`, `2000–2019`, `00 UTC`, `5` members, Leads `1–9`, `4,964` Indian mainland `0.25°` cells, `QUANTIZATION_TOLERANCE_MM = -0.15`), `DatasetManifest`, `ManifestEntry`, `ProvenanceRecord`, `NormalizedEventRecord`, `compute_config_digest()`, `BlockedDecisionError`, `ContractValidationError`.
- **[validators.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/validators.py):** `validate_forecast_product_identity`, `validate_lead_day`, `expected_03utc_window`, `validate_temporal_matching`, `validate_spatial_grid_metadata`, `validate_issue_time_causality`, `FORBIDDEN_FUTURE_OR_TARGET_FIELDS`.
- **[labeling.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/labeling.py):** `LabelingApprovalContract`, `LabelPairInput`, `RestrictedLabelRecord`, `ExcludedLabelRecord`, `LabelQualityReport`, `BustLabelEngine`, `assert_features_free_of_label_leakage` (reused directly by Part 1 `4.4` instead of cloning label logic).
- **[processors.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/processors.py) & [causality.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/causality.py):** Lossless `03Z–03Z` de-accumulator, India subgrid extractor, log sanitization, and baseline causal ensemble stats (`7` `causal_v1` fields).
- **Automated Regression Baseline:** `74/74` verified existing tests (`23` Phase 0 + `20` Phase 1 + `31` Phase 3).

### 1.3 Missing Functionality Required in Phase 4 Part 1 (`4.1–4.6`)
1. Formal **Target Computational Specification** module (`4.1`) separating target definitions (`T1`, `T2`, `T3b`), spatial/temporal aggregation metadata, incomplete observation semantics, and `C4` approval lock.
2. Standalone **Forecast-Error Calculation Engine** (`4.2`) computing signed/absolute/underprediction errors (`E = F - O`, `|F - O|`, `O - F`) with zero-tolerance matching checks and hand-calculated reference suite.
3. Standalone immutable **Threshold Application Module** (`4.3`) loading frozen threshold configs (`PHASE_4_PART_1_THRESHOLD_CONFIGURATION.json`), validating units (`mm/day`), applying strict `>` boundary rules (`< tau`, `== tau -> 0`, `> tau -> 1`), and blocking any threshold invention.
4. Integrated **Part 1 Pipeline & Independent Label Validator** (`4.4`, `4.5`) wiring `4.1 -> 4.2 -> 4.3 -> BustLabelEngine` and emitting label schemas + validation reports.
5. Explicit **Semantic Versioning & Compatibility Engine** (`4.6`) binding `target_version`, `error_version`, `threshold_version`, `label_version`, and SHA-256 dataset hashes into `PHASE_4_PART_1_VERSION_MANIFEST.json` and `PHASE_4_PART_1_HANDOFF_MANIFEST.json`.

### 1.4 Dependency Requirements, Scientific Assumptions & Governance Approvals
- **Approved Dependencies:** `C1 = Option A`, `C2 = Option A`, `C3 = Option A`.
- **Open Governance Gates:** **`C4` (`OPEN`)** — BUST target (`T1`/`T2`/`T3`) and $\tau$ are NOT formally approved; **`C5` (`OPEN`)** — multi-year IMD acquisition/derived-storage terms remain unresolved; **`AUD-013` (`UNRESOLVED`)**.
- **Critical Consequence for Part 1 (`4.1–4.6`):** Per Blueprint Section 8, because **`C4` is `OPEN`**, engineering implements **only permissible preparation code, schemas, error math, versioning, and explicit synthetic fixture validation**. Production threshold configs retain `"tau_mm": null, "c4_approved_by_owner": false`, and **zero production labels are fabricated**.
- **Data Availability:** `ind2019_rfp25.nc` + `12` correlated July 2019 events (`matched_cases.csv`); `2000–2018` IMD NetCDFs are **not** present locally and bulk pulls remain **`BLOCKED`** under `C5`.

### 1.5 Implementation Risks & Mitigations
- *Risk 1 (Silent threshold invention):* Mitigated by requiring explicit `tau_mm` inside caller-supplied synthetic test specs and locking `PHASE_4_PART_1_THRESHOLD_CONFIGURATION.json` with `status: "BLOCKED_C4_OPEN"`.
- *Risk 2 (Duplicating Phase 3 `labeling.py`):* Mitigated by having `backend/phase4_target/` wrap and compose `BustLabelEngine`, `validators.py`, and `contracts.py`.
- *Risk 3 (Crossing authorization boundary into Part 2):* Mitigated by executing **only Part 1 (`4.1–4.6`)**, producing its full handoff package, and stopping for Project Owner authorization before any `4.7–4.15` code is written.

### 1.6 Proposed Phase 4 File Structure (Part 1 Scope Only Initially)
- `backend/phase4_target/__init__.py`
- `backend/phase4_target/target_spec.py` (`4.1`)
- `backend/phase4_target/error_engine.py` (`4.2`)
- `backend/phase4_target/threshold_engine.py` (`4.3`)
- `backend/phase4_target/versioning.py` (`4.6`)
- `backend/phase4_target/part1_pipeline.py` (`4.4` & `4.5` + handoff builder)
- `backend/tests/phase4/test_part1_target_and_labels.py`

### 1.7 Testing Strategy
- Hand-calculated numeric error vectors (`0.0`, extremes, negative rejected, signed vs absolute, exact `== tau` boundary `0`), missing/incomplete obs exclusions, duplicate/temporal/spatial mismatch rejections, version incompatibility rejection, deterministic repeated SHA-256 verification, and full Phase 0 + 1 + 3 + 4 regression run.
