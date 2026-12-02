# CASTGUARD BACKEND BRAIN
## Master Backend Roadmap, Task Index & Progress Tracker

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Document role:** Single master index for all backend phases, sub-phases, status, dependencies, and detailed documentation  
**Roadmap baseline:** `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`  
**Current overall status:** `NOT STARTED`  
**Current active phase:** `PHASE 0 — Data Feasibility & Research Gate`  
**Document version:** 1.0

---

# 1. How to use this Brain

This file is the central index. It records **what work exists, where its detailed instructions live, what its status is, what is blocking it, and what has been verified**.

It is not a replacement for detailed task documents.

The mandatory hierarchy is:

```text
backend_brain.md
  └── Phase
       └── Sub-phase
            └── Detailed sub-phase Markdown file
                 └── Implementation record
                      └── Tests and evidence
                           └── Human verification
                                └── Brain status update
```

Rules:

1. Every phase and sub-phase has a stable numeric ID.
2. Every sub-phase has its own detailed Markdown file.
3. Detailed implementation notes, commands, test results, evidence, and limitations belong in that sub-phase file.
4. This Brain contains a concise status and a relative link to each detailed file.
5. Never mark a task `DONE` just because code or a document was created.
6. Never invent test results, data access, sample counts, or scientific findings.
7. Update this file whenever a task changes status, is blocked, is verified, or is approved.
8. Preserve the history of important decisions; do not silently overwrite scientific decisions.
9. Do not start dependent work when its prerequisite gate has failed.
10. Human project-owner approval is required at the defined approval gates.

## Status definitions

| Status | Meaning |
|---|---|
| `TODO` | Not started |
| `IN_PROGRESS` | Work is actively being performed |
| `IMPLEMENTED` | Code/artifact exists but has not yet passed verification |
| `TESTING` | Tests or validation are in progress |
| `DONE` | Acceptance criteria passed, evidence documented, and required human verification completed |
| `BLOCKED` | Required data, decision, access, dependency, or approval is missing |
| `DEFERRED` | Deliberately postponed or classified as a stretch goal |

**Initial status rule:** All tasks begin as `TODO`, unless actual work and evidence already exist. Do not infer completion from the existence of a file.

---

# 2. Project purpose and scientific boundary

CASTGUARD is a **Forecast Reliability Intelligence** system. It evaluates the reliability of a defined, existing rainfall forecast.

CASTGUARD does not:
- Generate a new weather forecast.
- Predict flood probability.
- Issue official flood warnings.
- Replace official forecasts, hydrological analysis, or emergency instructions.

`P(BUST)` means the probability that a defined forecast exceeds an approved, variable- and product-specific error threshold. It is **not** flood probability.

MVP operating mode: **historical replay first**.

Automated live ingestion, production monitoring, advanced OOD detection, and production-scale deployment are not mandatory for the initial MVP unless separately approved.

---

# 3. Overall phase dashboard

| Phase | Phase name | Status | Gate / dependency | Detailed index |
|---|---|---|---|---|
| 0 | Data Feasibility & Research Gate | `IN_PROGRESS` | First scientific gate | [Phase 0](#phase-0--data-feasibility--research-gate) |
| 1 | Backend Foundation & Environment Setup | `TODO` | May run in parallel with Phase 0 | [Phase 1](#phase-1--backend-foundation--environment-setup) |
| 2 | MVP Scientific Contract & System Decisions | `TODO` | Data feasibility findings required | [Phase 2](#phase-2--mvp-scientific-contract--system-decisions) |
| 3 | Data Ingestion & Processing Pipeline | `TODO` | Data gate and approved contract | [Phase 3](#phase-3--data-ingestion--processing-pipeline) |
| 4 | Bust Target, Labels & Feature Engineering | `TODO` | Valid matched cases and approved target | [Phase 4](#phase-4--bust-target-labels--feature-engineering) |
| 5 | Machine Learning Training & Evaluation | `TODO` | Valid labels, features, and split plan | [Phase 5](#phase-5--machine-learning-training--evaluation) |
| 6 | Reliability Intelligence & Safety Engine | `TODO` | Evaluated model and calibration | [Phase 6](#phase-6--reliability-intelligence--safety-engine) |
| 7 | FastAPI Scoring Service & Integration | `TODO` | Trusted cases and tested reliability engine | [Phase 7](#phase-7--fastapi-scoring-service--integration) |
| 8 | Testing, Verification & Integration Handoff | `TODO` | Integrated backend components | [Phase 8](#phase-8--testing-verification--integration-handoff) |

**Sequencing note:** Phase 1 foundation work can run in parallel with Phase 0. Large-scale processing, label generation, and model training must not begin until their scientific prerequisites are approved.

---

# 4. PHASE 0 — Data Feasibility & Research Gate

**Objective:** Prove that the candidate forecast and verification data can be accessed, inspected, aligned in time and space, and used to create a small reproducible real historical sample.

**Primary data owner:** Parinidhi  
**Technical support:** Backend Owner  
**Phase status:** `IN_PROGRESS`  
**Phase gate:** GO / CONDITIONAL GO / NO-GO

Candidate sources:
- GEFSv12 reforecast — forecast candidate; exact archive, product, fields, and coverage must be verified.
- IMD daily gridded rainfall — verification candidate; availability, coverage, units, and usage conditions must be verified.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 0.1 | Data Source Research | `TODO` | [0.1_data_source_research.md](docs/phase_00_data_feasibility/0.1_data_source_research.md) |
| 0.2 | Data Access Verification | `TODO` | [0.2_data_access_verification.md](docs/phase_00_data_feasibility/0.2_data_access_verification.md) |
| 0.3 | Data Structure Inspection | `TODO` | [0.3_data_structure_inspection.md](docs/phase_00_data_feasibility/0.3_data_structure_inspection.md) |
| 0.4 | Time Alignment Check | `TODO` | [0.4_time_alignment_check.md](docs/phase_00_data_feasibility/0.4_time_alignment_check.md) |
| 0.5 | Spatial Alignment Check | `TODO` | [0.5_spatial_alignment_check.md](docs/phase_00_data_feasibility/0.5_spatial_alignment_check.md) |
| 0.6 | Matched Sample Generation | `TODO` | [0.6_matched_sample_generation.md](docs/phase_00_data_feasibility/0.6_matched_sample_generation.md) |
| 0.7 | Feasibility Report & Go/No-Go | `TODO` | [0.7_feasibility_report.md](docs/phase_00_data_feasibility/0.7_feasibility_report.md) |

## Phase 0 sub-phase scope

### 0.1 — Data Source Research
- Identify official GEFSv12 reforecast archive and exact product/version.
- Identify forecast variables, ensemble members, issue cycles, lead coverage, temporal coverage, and spatial resolution.
- Identify official IMD rainfall verification source and its coverage, units, grid, format, and missing-value conventions.
- Record official URLs, provider documentation, access method, usage terms, and limitations.
- Distinguish verified facts from assumptions and open questions.

**Expected evidence:** Source register with official references and verified/unverified fields.

### 0.2 — Data Access Verification
- Retrieve a small permitted forecast sample.
- Retrieve a corresponding permitted verification sample.
- Record source identifiers, retrieval date, file size, and access method.
- Verify that the files are readable and usage terms are understood.
- Document authentication, rate-limit, access, or licensing blockers.
- Never claim a download or access success that did not occur.

**Expected evidence:** Actual sample files or a clearly documented access blocker.

### 0.3 — Data Structure Inspection
- Inspect actual file formats and metadata.
- Identify variables, dimensions, coordinates, units, members, issue times, valid times, and lead times.
- Inspect missing values, incomplete records, and corrupt files.
- Choose parsers only after the actual formats are known.
- Create a reproducible sample-inspection script when real files are available.

**Expected evidence:** Metadata summary and reproducible inspection output/script.

### 0.4 — Time Alignment Check
- Interpret forecast issue time, valid time, lead time, and accumulation window.
- Interpret verification observation period and day-boundary convention.
- Normalize internal timestamps to UTC where appropriate while preserving original metadata.
- Establish and test a defensible forecast/verification time-matching rule.
- Reject ambiguous or non-comparable windows.

**Expected evidence:** Documented matching rule and hand-checked examples.

### 0.5 — Spatial Alignment Check
- Inspect forecast and verification coordinates, CRS, grid resolution, orientation, and coverage.
- Evaluate grid-cell, basin-mean, or sub-basin support.
- Define required masks, aggregation, interpolation (if justified), and edge handling.
- Identify whether basin boundary data are required and available.
- Do not invent coordinates or boundaries.

**Expected evidence:** Spatial compatibility assessment and justified proposed method.

### 0.6 — Matched Sample Generation
- Generate matched forecast/verification cases only after time and spatial rules are defensible.
- Create stable case IDs.
- Preserve source references and relevant issue/valid-time metadata.
- Record excluded cases, missingness, and exclusion reasons.
- Verify selected cases manually against original source records.
- Run the process repeatedly and compare outputs.
- Synthetic fixtures may test software only; they cannot establish real data feasibility or forecast skill.

**Expected evidence:** Reproducible real matched sample, case manifest, and quality summary—or explicit blocker.

### 0.7 — Feasibility Report & Go/No-Go
- Audit source access, terms, fields, units, temporal and spatial support, matching, sample count, missingness, and reproducibility.
- Separate verified facts, assumptions, proposed decisions, and unresolved questions.
- Issue GO, CONDITIONAL GO, or NO-GO with evidence.
- State conditions, owners, and next steps.
- Do not force a GO decision by fabricating data or labels.

**Expected evidence:** `PHASE_0_FINAL_REPORT.md` and a justified decision.

### Phase 0 exit criteria
- A real matched sample exists, or the report explicitly records why it cannot be produced.
- Forecast and verification windows are scientifically comparable.
- Spatial support is defensible.
- Data access and usage terms are documented.
- Matching is reproducible.
- Human project owner reviews and approves the gate decision.

**Phase 0 overall report:** `docs/phase_00_data_feasibility/PHASE_0_FINAL_REPORT.md`  
**Current blockers:** `Not yet assessed — update after execution.`  
**Human approval:** `PENDING`

---

# 5. PHASE 1 — Backend Foundation & Environment Setup

**Objective:** Create a minimal, secure, reproducible, testable backend skeleton. This phase may run in parallel with Phase 0.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 1.1 | Repository Setup | `TODO` | [1.1_repository_setup.md](docs/phase_01_foundation/1.1_repository_setup.md) |
| 1.2 | Python Environment | `TODO` | [1.2_python_environment.md](docs/phase_01_foundation/1.2_python_environment.md) |
| 1.3 | FastAPI Initialization | `TODO` | [1.3_fastapi_initialization.md](docs/phase_01_foundation/1.3_fastapi_initialization.md) |
| 1.4 | Configuration Management | `TODO` | [1.4_configuration_management.md](docs/phase_01_foundation/1.4_configuration_management.md) |
| 1.5 | Security Foundation | `TODO` | [1.5_security_foundation.md](docs/phase_01_foundation/1.5_security_foundation.md) |
| 1.6 | Logging System | `TODO` | [1.6_logging_system.md](docs/phase_01_foundation/1.6_logging_system.md) |
| 1.7 | Initial Pydantic Schemas | `TODO` | [1.7_initial_pydantic_schemas.md](docs/phase_01_foundation/1.7_initial_pydantic_schemas.md) |
| 1.8 | Health API | `TODO` | [1.8_health_api.md](docs/phase_01_foundation/1.8_health_api.md) |
| 1.9 | Initial Testing | `TODO` | [1.9_initial_testing.md](docs/phase_01_foundation/1.9_initial_testing.md) |
| 1.10 | Documentation System Setup | `TODO` | [1.10_documentation_system_setup.md](docs/phase_01_foundation/1.10_documentation_system_setup.md) |

## Phase 1 sub-phase scope

### 1.1 — Repository Setup
- Confirm repository root and backend location.
- Establish app, tests, docs, offline model-training, and data directory boundaries.
- Add README and project conventions.
- Avoid duplicate or premature files.

### 1.2 — Python Environment
- Select Python version.
- Create virtual environment instructions.
- Choose one dependency manifest (`pyproject.toml` or `requirements.txt`).
- Pin dependencies and verify clean installation.

### 1.3 — FastAPI Initialization
- Create FastAPI entry point and application factory/configuration as appropriate.
- Register route structure.
- Verify local startup and clean shutdown.

### 1.4 — Configuration Management
- Load settings from environment variables.
- Create placeholder-only `.env.example`.
- Keep local `.env` ignored by Git.
- Validate required configuration safely.

### 1.5 — Security Foundation
- Protect secrets and local data.
- Add appropriate `.gitignore` rules.
- Avoid exposing secrets, internal paths, and stack traces.
- Establish safe file/artifact access boundaries.

### 1.6 — Logging System
- Configure structured logging and log levels.
- Include useful request/task context.
- Exclude secrets and unnecessary sensitive data.
- Test safe error logging.

### 1.7 — Initial Pydantic Schemas
- Define initial settings and health schemas.
- Establish validation conventions.
- Defer final scoring contract to the approved API contract.

### 1.8 — Health API
- Implement `GET /api/v1/health`.
- Report service readiness safely.
- Add model readiness only when model artifacts exist.

### 1.9 — Initial Testing
- Configure pytest and a standard test command.
- Test startup, configuration, and health route.
- Verify from a clean environment.

### 1.10 — Documentation System Setup
- Initialize this `backend_brain.md`.
- Create phase documentation directories.
- Create detailed sub-phase Markdown files from the approved template.
- Ensure every sub-phase is linked here.

**Phase 1 exit criteria:** Clean setup, working health route, initial tests passing, safe configuration, and documentation tracker initialized.

---

# 6. PHASE 2 — MVP Scientific Contract & System Decisions

**Objective:** Approve and version the scientific definition before large-scale data processing and model development.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 2.1 | Basin Selection | `TODO` | [2.1_basin_selection.md](docs/phase_02_mvp_contract/2.1_basin_selection.md) |
| 2.2 | Forecast Product Selection | `TODO` | [2.2_forecast_product_selection.md](docs/phase_02_mvp_contract/2.2_forecast_product_selection.md) |
| 2.3 | Variable & Forecast Statistic Selection | `TODO` | [2.3_variable_and_statistic_selection.md](docs/phase_02_mvp_contract/2.3_variable_and_statistic_selection.md) |
| 2.4 | Temporal Definition | `TODO` | [2.4_temporal_definition.md](docs/phase_02_mvp_contract/2.4_temporal_definition.md) |
| 2.5 | Verification Source Selection | `TODO` | [2.5_verification_source_selection.md](docs/phase_02_mvp_contract/2.5_verification_source_selection.md) |
| 2.6 | Spatial Support Definition | `TODO` | [2.6_spatial_support_definition.md](docs/phase_02_mvp_contract/2.6_spatial_support_definition.md) |
| 2.7 | Bust Definition | `TODO` | [2.7_bust_definition.md](docs/phase_02_mvp_contract/2.7_bust_definition.md) |
| 2.8 | Bust Threshold / Category Rule | `TODO` | [2.8_bust_threshold_rule.md](docs/phase_02_mvp_contract/2.8_bust_threshold_rule.md) |
| 2.9 | Case & Lead-Time Definition | `TODO` | [2.9_case_and_lead_definition.md](docs/phase_02_mvp_contract/2.9_case_and_lead_definition.md) |
| 2.10 | Dataset Split & Evaluation Plan | `TODO` | [2.10_split_and_evaluation_plan.md](docs/phase_02_mvp_contract/2.10_split_and_evaluation_plan.md) |
| 2.11 | MVP Contract Approval | `TODO` | [2.11_mvp_contract_approval.md](docs/phase_02_mvp_contract/2.11_mvp_contract_approval.md) |

## Phase 2 sub-phase scope

- **2.1 Basin Selection:** Choose basin/sub-region using verified data coverage and documented rationale.
- **2.2 Forecast Product Selection:** Freeze exact forecast archive, product, version, fields, cycles, members, and lead coverage.
- **2.3 Variable & Statistic:** Define rainfall variable, units, and forecast statistic.
- **2.4 Temporal Definition:** Define issue time, lead, valid window, and accumulation period.
- **2.5 Verification Source:** Confirm verification product, coverage, units, resolution, and usage terms.
- **2.6 Spatial Support:** Select grid-cell, basin-average, or sub-basin support and define mapping.
- **2.7 Bust Definition:** Define error metric and event interpretation.
- **2.8 Threshold Rule:** Justify and freeze threshold/category rule without test-set tuning.
- **2.9 Case & Lead Definition:** Define sample unit, lead buckets, and dependence/grouping rules.
- **2.10 Split & Evaluation:** Freeze chronological splits, primary metric, success rule, minimum sample expectations, and uncertainty reporting.
- **2.11 Approval:** Publish versioned `MVP_CONTRACT.md` and record human approval.

**Phase 2 exit criteria:** Scientific choices are documented, versioned, justified, and approved. Unresolved choices remain explicitly `OPEN`.

---

# 7. PHASE 3 — Data Ingestion & Processing Pipeline

**Objective:** Build reproducible offline readers and processing steps to create validated historical cases.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 3.1 | Forecast Source Reader | `TODO` | [3.1_forecast_source_reader.md](docs/phase_03_data_pipeline/3.1_forecast_source_reader.md) |
| 3.2 | Verification Source Reader | `TODO` | [3.2_verification_source_reader.md](docs/phase_03_data_pipeline/3.2_verification_source_reader.md) |
| 3.3 | Raw Data Preservation & Lineage | `TODO` | [3.3_raw_data_preservation.md](docs/phase_03_data_pipeline/3.3_raw_data_preservation.md) |
| 3.4 | Metadata Extraction | `TODO` | [3.4_metadata_extraction.md](docs/phase_03_data_pipeline/3.4_metadata_extraction.md) |
| 3.5 | Timestamp Normalization | `TODO` | [3.5_timestamp_normalization.md](docs/phase_03_data_pipeline/3.5_timestamp_normalization.md) |
| 3.6 | Data Validation | `TODO` | [3.6_data_validation.md](docs/phase_03_data_pipeline/3.6_data_validation.md) |
| 3.7 | Missing Data Handling | `TODO` | [3.7_missing_data_handling.md](docs/phase_03_data_pipeline/3.7_missing_data_handling.md) |
| 3.8 | Temporal Alignment | `TODO` | [3.8_temporal_alignment.md](docs/phase_03_data_pipeline/3.8_temporal_alignment.md) |
| 3.9 | Spatial Alignment | `TODO` | [3.9_spatial_alignment.md](docs/phase_03_data_pipeline/3.9_spatial_alignment.md) |
| 3.10 | Matched Historical Case Generation | `TODO` | [3.10_matched_case_generation.md](docs/phase_03_data_pipeline/3.10_matched_case_generation.md) |
| 3.11 | Data Quality & Reproducibility Report | `TODO` | [3.11_data_quality_report.md](docs/phase_03_data_pipeline/3.11_data_quality_report.md) |

## Phase 3 sub-phase scope

- **3.1 Forecast Reader:** Read the selected forecast format and report invalid/corrupt inputs.
- **3.2 Verification Reader:** Read the selected observation format and required fields.
- **3.3 Raw Preservation:** Preserve permitted raw files and record source metadata/checksums.
- **3.4 Metadata:** Extract issue/valid time, lead, coordinates, units, members, and version.
- **3.5 Time Normalization:** Normalize internal timestamps to UTC while preserving original metadata.
- **3.6 Validation:** Validate variables, units, dimensions, coordinates, and completeness.
- **3.7 Missing Data:** Define missingness and quality flags; never confuse missing with zero rainfall.
- **3.8 Temporal Alignment:** Apply approved forecast/verification window matching.
- **3.9 Spatial Alignment:** Apply approved grid/basin mapping and aggregation.
- **3.10 Case Generation:** Generate stable case IDs and separate feature inputs from verification labels.
- **3.11 Quality Report:** Report counts, exclusions, missingness, lineage, and repeatability.

**Phase 3 exit criteria:** Validated, reproducible historical cases with traceable sources and documented quality.

---

# 8. PHASE 4 — Bust Target, Labels & Feature Engineering

**Objective:** Create approved historical labels and issue-time-safe model features.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 4.1 | Target Definition Implementation | `TODO` | [4.1_target_definition_implementation.md](docs/phase_04_target_features/4.1_target_definition_implementation.md) |
| 4.2 | Forecast Error Calculation | `TODO` | [4.2_forecast_error_calculation.md](docs/phase_04_target_features/4.2_forecast_error_calculation.md) |
| 4.3 | Bust Threshold Application | `TODO` | [4.3_bust_threshold_application.md](docs/phase_04_target_features/4.3_bust_threshold_application.md) |
| 4.4 | Label Generation | `TODO` | [4.4_label_generation.md](docs/phase_04_target_features/4.4_label_generation.md) |
| 4.5 | Label Validation | `TODO` | [4.5_label_validation.md](docs/phase_04_target_features/4.5_label_validation.md) |
| 4.6 | Label & Target Versioning | `TODO` | [4.6_label_versioning.md](docs/phase_04_target_features/4.6_label_versioning.md) |
| 4.7 | Feature Schema Definition | `TODO` | [4.7_feature_schema_definition.md](docs/phase_04_target_features/4.7_feature_schema_definition.md) |
| 4.8 | Ensemble Centre Features | `TODO` | [4.8_ensemble_centre_features.md](docs/phase_04_target_features/4.8_ensemble_centre_features.md) |
| 4.9 | Ensemble Spread Features | `TODO` | [4.9_ensemble_spread_features.md](docs/phase_04_target_features/4.9_ensemble_spread_features.md) |
| 4.10 | Ensemble Agreement Features | `TODO` | [4.10_ensemble_agreement_features.md](docs/phase_04_target_features/4.10_ensemble_agreement_features.md) |
| 4.11 | Lead-Time Features | `TODO` | [4.11_lead_time_features.md](docs/phase_04_target_features/4.11_lead_time_features.md) |
| 4.12 | Forecast Cycle Stability Features | `TODO` | [4.12_cycle_stability_features.md](docs/phase_04_target_features/4.12_cycle_stability_features.md) |
| 4.13 | Missingness & Quality Features | `TODO` | [4.13_missingness_quality_features.md](docs/phase_04_target_features/4.13_missingness_quality_features.md) |
| 4.14 | Issue-Time Leakage Prevention | `TODO` | [4.14_issue_time_leakage_prevention.md](docs/phase_04_target_features/4.14_issue_time_leakage_prevention.md) |
| 4.15 | Feature Validation | `TODO` | [4.15_feature_validation.md](docs/phase_04_target_features/4.15_feature_validation.md) |

## Phase 4 sub-phase scope

- **4.1 Target Implementation:** Implement the approved versioned target definition.
- **4.2 Error Calculation:** Calculate forecast error and validate against hand-checked cases.
- **4.3 Threshold Application:** Apply the frozen threshold/category rule.
- **4.4 Labels:** Generate labels and report class counts, missing labels, and exclusions.
- **4.5 Label Validation:** Test boundaries, missing verification, and hand-computed examples.
- **4.6 Versioning:** Version target and label-generation logic.
- **4.7 Feature Schema:** Define names, types, units, order, source, and missing policy.
- **4.8 Ensemble Centre:** Compute supported mean/median or other approved centre statistics.
- **4.9 Ensemble Spread:** Compute supported standard deviation, IQR, quantiles, and spread.
- **4.10 Agreement:** Compute justified member agreement/disagreement measures.
- **4.11 Lead Time:** Encode approved forecast lead information.
- **4.12 Cycle Stability:** Use earlier cycles only if available by issue time `t0`.
- **4.13 Missingness/Quality:** Preserve explicit missingness and quality flags.
- **4.14 Leakage Prevention:** Prevent later observations, labels, and later cycles from entering inference features.
- **4.15 Feature Validation:** Verify units, schema, deterministic output, and train/inference compatibility.

**Phase 4 exit criteria:** Versioned labels and features, passing hand checks, and automated issue-time leakage tests.

---

# 9. PHASE 5 — Machine Learning Training & Evaluation

**Objective:** Compare simple baselines and LightGBM fairly, fit calibration on validation data, and evaluate on untouched test cases.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 5.1 | Chronological Dataset Splitting | `TODO` | [5.1_chronological_dataset_splitting.md](docs/phase_05_ml_evaluation/5.1_chronological_dataset_splitting.md) |
| 5.2 | Historical Bust-Rate Baseline | `TODO` | [5.2_historical_bust_rate_baseline.md](docs/phase_05_ml_evaluation/5.2_historical_bust_rate_baseline.md) |
| 5.3 | Spread-Only Baseline | `TODO` | [5.3_spread_only_baseline.md](docs/phase_05_ml_evaluation/5.3_spread_only_baseline.md) |
| 5.4 | LightGBM Training | `TODO` | [5.4_lightgbm_training.md](docs/phase_05_ml_evaluation/5.4_lightgbm_training.md) |
| 5.5 | Model Comparison | `TODO` | [5.5_model_comparison.md](docs/phase_05_ml_evaluation/5.5_model_comparison.md) |
| 5.6 | Probability Calibration | `TODO` | [5.6_probability_calibration.md](docs/phase_05_ml_evaluation/5.6_probability_calibration.md) |
| 5.7 | Predictive Performance Evaluation | `TODO` | [5.7_predictive_performance_evaluation.md](docs/phase_05_ml_evaluation/5.7_predictive_performance_evaluation.md) |
| 5.8 | Calibration Evaluation | `TODO` | [5.8_calibration_evaluation.md](docs/phase_05_ml_evaluation/5.8_calibration_evaluation.md) |
| 5.9 | Model Artifact Packaging | `TODO` | [5.9_model_artifact_packaging.md](docs/phase_05_ml_evaluation/5.9_model_artifact_packaging.md) |
| 5.10 | Model Version Management | `TODO` | [5.10_model_version_management.md](docs/phase_05_ml_evaluation/5.10_model_version_management.md) |

## Phase 5 sub-phase scope

- **5.1 Split:** Implement approved chronological split and grouping safeguards.
- **5.2 Historical Baseline:** Estimate bust rate using training data only.
- **5.3 Spread Baseline:** Implement and freeze spread-only baseline.
- **5.4 LightGBM:** Train using the approved feature schema and reproducible configuration.
- **5.5 Comparison:** Compare all approaches on identical untouched test cases.
- **5.6 Calibration:** Fit the selected calibrator on validation data only.
- **5.7 Metrics:** Report Brier score, PR-AUC, precision/recall where appropriate, prevalence, counts, and limitations.
- **5.8 Calibration Review:** Produce calibration plots and assess reliability where sample size permits.
- **5.9 Packaging:** Package model, calibrator, schema, target, split, and version metadata.
- **5.10 Versioning:** Track artifact compatibility and training lineage.

**Phase 5 exit criteria:** Reproducible artifacts and a fair, honest evaluation report. No promise that LightGBM will outperform either baseline.

---

# 10. PHASE 6 — Reliability Intelligence & Safety Engine

**Objective:** Convert calibrated model output into a bounded reliability state, or abstain when the input/evidence is not valid for scoring.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 6.1 | Input Quality Engine | `TODO` | [6.1_input_quality_engine.md](docs/phase_06_reliability_safety/6.1_input_quality_engine.md) |
| 6.2 | Supported Scope Validation | `TODO` | [6.2_supported_scope_validation.md](docs/phase_06_reliability_safety/6.2_supported_scope_validation.md) |
| 6.3 | Model & Feature Compatibility | `TODO` | [6.3_model_feature_compatibility.md](docs/phase_06_reliability_safety/6.3_model_feature_compatibility.md) |
| 6.4 | Prediction & Calibration Integration | `TODO` | [6.4_prediction_calibration_integration.md](docs/phase_06_reliability_safety/6.4_prediction_calibration_integration.md) |
| 6.5 | Reliability State Threshold Policy | `TODO` | [6.5_reliability_state_threshold_policy.md](docs/phase_06_reliability_safety/6.5_reliability_state_threshold_policy.md) |
| 6.6 | TRUST / No Elevated Bust Signal | `TODO` | [6.6_no_elevated_bust_signal.md](docs/phase_06_reliability_safety/6.6_no_elevated_bust_signal.md) |
| 6.7 | CAUTION State | `TODO` | [6.7_caution_state.md](docs/phase_06_reliability_safety/6.7_caution_state.md) |
| 6.8 | ABSTAIN State | `TODO` | [6.8_abstain_state.md](docs/phase_06_reliability_safety/6.8_abstain_state.md) |
| 6.9 | Reason Codes | `TODO` | [6.9_reason_codes.md](docs/phase_06_reliability_safety/6.9_reason_codes.md) |
| 6.10 | Evidence Generation | `TODO` | [6.10_evidence_generation.md](docs/phase_06_reliability_safety/6.10_evidence_generation.md) |
| 6.11 | Response Invariants | `TODO` | [6.11_response_invariants.md](docs/phase_06_reliability_safety/6.11_response_invariants.md) |
| 6.12 | Reliability Safety Tests | `TODO` | [6.12_reliability_safety_tests.md](docs/phase_06_reliability_safety/6.12_reliability_safety_tests.md) |

## Phase 6 sub-phase scope

- **6.1 Input Quality:** Validate required fields, completeness, missingness, units, timestamps, and ensemble integrity.
- **6.2 Scope:** Validate supported basin, product, version, variable, and lead.
- **6.3 Compatibility:** Validate model, feature schema, target, and artifact versions.
- **6.4 Prediction/Calibration:** Run compatible model and fitted calibrator; expose calibrated `p_bust`.
- **6.5 Threshold Policy:** Define and version state thresholds using validation data.
- **6.6 TRUST:** User-facing label must be “No elevated bust signal”; never imply guaranteed safety.
- **6.7 CAUTION:** Indicate elevated/conditional bust signal with evidence and reason codes.
- **6.8 ABSTAIN:** Return no probability when evidence is insufficient or scope/input is unsupported.
- **6.9 Reason Codes:** Maintain stable machine-readable codes and user-readable descriptions.
- **6.10 Evidence:** Ground explanations in available forecast features and metadata.
- **6.11 Invariants:** ABSTAIN requires `abstained=true` and `p_bust=null`; scored states require finite calibrated probability in `[0,1]`.
- **6.12 Safety Tests:** Test invalid, incomplete, unsupported, boundary, and valid cases.

**Stretch:** Advanced OOD detection is optional and must be justified and validated. Basic range checks are not a guarantee of detecting unfamiliar weather regimes.

**Phase 6 exit criteria:** Quality/scope checks, calibrated scoring, state policy, abstention, reason codes, and invariants pass tests.

---

# 11. PHASE 7 — FastAPI Scoring Service & Integration

**Objective:** Expose read-only, trusted case-based reliability scoring through FastAPI.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 7.1 | API Architecture | `TODO` | [7.1_api_architecture.md](docs/phase_07_fastapi/7.1_api_architecture.md) |
| 7.2 | Scoring Request Schema | `TODO` | [7.2_scoring_request_schema.md](docs/phase_07_fastapi/7.2_scoring_request_schema.md) |
| 7.3 | Scoring Response Schema | `TODO` | [7.3_scoring_response_schema.md](docs/phase_07_fastapi/7.3_scoring_response_schema.md) |
| 7.4 | Trusted Case Repository | `TODO` | [7.4_trusted_case_repository.md](docs/phase_07_fastapi/7.4_trusted_case_repository.md) |
| 7.5 | Model Loader | `TODO` | [7.5_model_loader.md](docs/phase_07_fastapi/7.5_model_loader.md) |
| 7.6 | Prediction Service | `TODO` | [7.6_prediction_service.md](docs/phase_07_fastapi/7.6_prediction_service.md) |
| 7.7 | Reliability Orchestration | `TODO` | [7.7_reliability_orchestration.md](docs/phase_07_fastapi/7.7_reliability_orchestration.md) |
| 7.8 | Evidence & Provenance | `TODO` | [7.8_evidence_and_provenance.md](docs/phase_07_fastapi/7.8_evidence_and_provenance.md) |
| 7.9 | Health & Readiness API | `TODO` | [7.9_health_readiness_api.md](docs/phase_07_fastapi/7.9_health_readiness_api.md) |
| 7.10 | Reliability Scoring API | `TODO` | [7.10_reliability_scoring_api.md](docs/phase_07_fastapi/7.10_reliability_scoring_api.md) |
| 7.11 | API Error Handling | `TODO` | [7.11_api_error_handling.md](docs/phase_07_fastapi/7.11_api_error_handling.md) |
| 7.12 | OpenAPI & Integration Contract | `TODO` | [7.12_openapi_integration_contract.md](docs/phase_07_fastapi/7.12_openapi_integration_contract.md) |

## Phase 7 sub-phase scope

- **7.1 API Architecture:** Separate routes, schemas, repositories, services, and ML modules; keep offline processing outside request handlers.
- **7.2 Request Schema:** Accept known `case_id` and optional expected feature schema version.
- **7.3 Response Schema:** Return status, label, `p_bust`, abstention flag, target ID, evidence, reason codes, and provenance.
- **7.4 Case Repository:** Resolve immutable trusted replay records; reject unknown IDs; do not expose verification labels to scoring.
- **7.5 Model Loader:** Load trusted versioned artifacts and check compatibility; never train at startup or per request.
- **7.6 Prediction Service:** Resolve features and run prediction/calibration.
- **7.7 Orchestration:** Apply case resolution, quality, scope, prediction, calibration, and state policy in order.
- **7.8 Provenance:** Include source, product, issue/valid time, pipeline, schema, model, and calibrator versions where available.
- **7.9 Health:** Report service/model readiness safely.
- **7.10 Score Endpoint:** Implement `POST /api/v1/reliability/score`.
- **7.11 Errors:** Handle malformed request, unknown case, unsupported scope, missing artifact, and internal failure safely.
- **7.12 OpenAPI:** Publish reviewed schemas, examples, reason codes, and frontend handoff contract.

**Phase 7 exit criteria:** Tested read-only scoring endpoint, trusted case resolution, safe errors, response invariants, provenance, and OpenAPI documentation.

---

# 12. PHASE 8 — Testing, Verification & Integration Handoff

**Objective:** Verify the complete backend and make it reproducible for another teammate.

| ID | Sub-phase | Status | Detailed documentation |
|---|---|---|---|
| 8.1 | Clean Environment Tests | `TODO` | [8.1_clean_environment_tests.md](docs/phase_08_testing_handoff/8.1_clean_environment_tests.md) |
| 8.2 | Data Reader Tests | `TODO` | [8.2_data_reader_tests.md](docs/phase_08_testing_handoff/8.2_data_reader_tests.md) |
| 8.3 | Time & Spatial Alignment Tests | `TODO` | [8.3_alignment_tests.md](docs/phase_08_testing_handoff/8.3_alignment_tests.md) |
| 8.4 | Target & Label Tests | `TODO` | [8.4_target_label_tests.md](docs/phase_08_testing_handoff/8.4_target_label_tests.md) |
| 8.5 | Split & Leakage Tests | `TODO` | [8.5_split_leakage_tests.md](docs/phase_08_testing_handoff/8.5_split_leakage_tests.md) |
| 8.6 | Feature Tests | `TODO` | [8.6_feature_tests.md](docs/phase_08_testing_handoff/8.6_feature_tests.md) |
| 8.7 | Model & Artifact Tests | `TODO` | [8.7_model_artifact_tests.md](docs/phase_08_testing_handoff/8.7_model_artifact_tests.md) |
| 8.8 | Calibration Tests | `TODO` | [8.8_calibration_tests.md](docs/phase_08_testing_handoff/8.8_calibration_tests.md) |
| 8.9 | Reliability & Abstention Tests | `TODO` | [8.9_reliability_abstention_tests.md](docs/phase_08_testing_handoff/8.9_reliability_abstention_tests.md) |
| 8.10 | API Contract Tests | `TODO` | [8.10_api_contract_tests.md](docs/phase_08_testing_handoff/8.10_api_contract_tests.md) |
| 8.11 | End-to-End Historical Replay | `TODO` | [8.11_end_to_end_historical_replay.md](docs/phase_08_testing_handoff/8.11_end_to_end_historical_replay.md) |
| 8.12 | Provenance Audit | `TODO` | [8.12_provenance_audit.md](docs/phase_08_testing_handoff/8.12_provenance_audit.md) |
| 8.13 | Security Audit | `TODO` | [8.13_security_audit.md](docs/phase_08_testing_handoff/8.13_security_audit.md) |
| 8.14 | Backend Runbook | `TODO` | [8.14_backend_runbook.md](docs/phase_08_testing_handoff/8.14_backend_runbook.md) |
| 8.15 | Frontend Integration Handoff | `TODO` | [8.15_frontend_integration_handoff.md](docs/phase_08_testing_handoff/8.15_frontend_integration_handoff.md) |

## Phase 8 sub-phase scope

- **8.1 Clean Environment:** Prove setup and tests work from a clean environment.
- **8.2 Readers:** Test valid, invalid, unsupported, and corrupt data.
- **8.3 Alignment:** Test hand-checked time windows and spatial mappings.
- **8.4 Target/Labels:** Test errors, thresholds, labels, and missing verification.
- **8.5 Leakage:** Verify chronology, grouping, and issue-time causality.
- **8.6 Features:** Test values, units, schema, missingness, and reproducibility.
- **8.7 Model/Artifacts:** Test loading, compatibility, and prediction.
- **8.8 Calibration:** Test calibrator compatibility and probability output.
- **8.9 Reliability:** Test states, abstention, reason codes, and invariants.
- **8.10 API:** Test valid/invalid requests, unknown cases, and error responses.
- **8.11 Replay:** Verify deterministic end-to-end replay and provenance.
- **8.12 Provenance:** Audit traceability of data, target, features, model, and calibrator.
- **8.13 Security:** Check secrets, restricted data, logs, and access boundaries.
- **8.14 Runbook:** Document setup, configuration, tests, replay, startup, and troubleshooting.
- **8.15 Handoff:** Give frontend owner the API contract, examples, labels, reason codes, and provenance fields.

**Phase 8 exit criteria:** Passing verification suite, reproducible replay, security/provenance audit, runbook, and frontend handoff.

---

# 13. Global rules and stop conditions

1. Historical replay first; live ingestion is deferred.
2. Data feasibility must be demonstrated before large-scale processing or model training.
3. Scientific choices must be documented and approved; do not guess.
4. Only information available at forecast issue time `t0` may be used as inference features.
5. Future observations and verification labels are for offline labels/evaluation only.
6. MVP scoring resolves a trusted `case_id`; arbitrary client features are not trusted by default.
7. Baselines and model use the same untouched test cases.
8. Calibration is fitted using validation data only.
9. Do not promise LightGBM beats baselines.
10. Unsupported or insufficient-evidence cases must abstain.
11. `p_bust` is not flood probability.
12. Local `.env` is ignored; only placeholder `.env.example` is committed.
13. Offline ingestion/training is separate from online API scoring.
14. Do not add a database, live ingestion, or production deployment before the replay path needs them.
15. Synthetic fixtures test software behaviour only; they do not establish real forecast skill.
16. Never mark a task `DONE` without test evidence and required human verification.

---

# 14. Current project control panel

| Item | Current value |
|---|---|
| Current phase | Phase 0 — Data Feasibility |
| Current sub-phase | 0.1 — Data Source Research |
| Overall backend status | `NOT STARTED` |
| Phase 0 status | `IN_PROGRESS` only when execution has actually begun; otherwise `TODO` |
| Phase 0 gate decision | `PENDING` |
| Phase 1 authorization | `NOT STARTED` |
| Model training authorization | `NOT AUTHORIZED` |
| Live ingestion authorization | `NOT AUTHORIZED` |
| Last verified update | `Not recorded` |
| Current blocker | `Not assessed` |
| Next action | Execute/review Phase 0.1 |

**Important:** Update the values above to reflect actual workspace evidence. If Phase 0 execution has not started, change Phase 0 and 0.1 to `TODO`. Do not leave a status that falsely implies work has begun.

---

# 15. Task update log

Append a new entry whenever a meaningful status, decision, blocker, or approval changes.

| Date | Task ID | Previous status | New status | Evidence/reference | Updated by |
|---|---|---|---|---|---|
| Not recorded | — | — | — | Initial Brain template | Project setup |

---

# 16. Phase completion record

Do not fill this section until a phase has genuinely passed its exit criteria.

| Phase | Completion status | Completion report | Human approval | Date |
|---|---|---|---|---|
| 0 | `TODO` | `docs/phase_00_data_feasibility/PHASE_0_FINAL_REPORT.md` | `PENDING` | — |
| 1 | `TODO` | To be created | `PENDING` | — |
| 2 | `TODO` | To be created | `PENDING` | — |
| 3 | `TODO` | To be created | `PENDING` | — |
| 4 | `TODO` | To be created | `PENDING` | — |
| 5 | `TODO` | To be created | `PENDING` | — |
| 6 | `TODO` | To be created | `PENDING` | — |
| 7 | `TODO` | To be created | `PENDING` | — |
| 8 | `TODO` | To be created | `PENDING` | — |

---

**END OF CASTGUARD BACKEND BRAIN**
