# CASTGUARD — Phase 3 Workability & Pre-Execution Dependency Assessment

**Assessment Date:** `2026-12-02`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`

---

## PART 1 — Pre-Execution Master Repository Inventory Summary

- **Existing Implementation Verified:**
  - **Phase 0 (`backend/model_training/scripts/`):** `inspect_phase0_samples.py`, `check_time_alignment.py`, `check_spatial_alignment.py`, `generate_matched_samples.py` (`4` scripts).
  - **Phase 1 (`backend/app/`):** `main.py` (`create_app`), `core/config.py`, `core/logging.py`, `core/exceptions.py`, `utils/redaction.py`, `schemas/common.py`, `services/health_service.py`, `api/routes/health.py` (`16` package `.py` files total under `backend/__init__.py` + `backend/app/`).
- **Existing Tests Verified Baseline:** `43/43` passing (`20` Phase 1 under `backend/tests/` + `23` Phase 0 under `backend/model_training/tests/`), `pip check` `rc=0`, Python `3.11.9`.
- **Existing Datasets Verified:** `46` unique manifest-verified files (`252,168,389 B`, `23` GRIB2 + `22` `.idx` + `ind2019_rfp25.nc`) and `matched_cases.csv` (`59,568` rows / `12` events across `1` July 2019 spell), plus `matched_events_summary.csv` & `excluded_cases.csv`.
- **Missing Dependencies / Artifacts:**
  - `CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` (`AUD-013`) missing.
  - Multi-year `2000–2018` IMD NetCDF & GEFSv12 `2000–2019` archives not downloaded.
  - LightGBM / ML calibration libraries (`lightgbm`, `scikit-learn`) and `pyarrow` are **NOT** currently in `requirements.txt`.
- **Open Decisions:** **`C4`** (`OPEN`), **`C5`** (`OPEN`), **`AUD-013`** (`UNRESOLVED`). **`C1`, `C2`, `C3` (`Option A` each)** are **`APPROVED_BY_PROJECT_OWNER`**.
- **Security / Data / Scientific / Git Risks:**
  - **Security:** Keep `.env` absent/gitignored, redact tokens via `redaction.py`, prevent raw IMD leakage.
  - **Data Quality:** `3.21%` (`9,561`) India GRIB2 quantization clamps (`-0.09 mm`), `32.1%–49.9%` IMD transboundary masking, multi-year `2000–2019` IMD mask invariance unverified beyond 2019.
  - **Scientific:** `matched_cases.csv` has only `12` correlated events (no ML sufficiency); no invented $\tau$ allowed before `C4`.
  - **Git Tracking:** Root `.git/` has `0` commits (`36` untracked paths `??`), non-empty working tree; raw & processed datasets strictly gitignored today (`0` tracked restricted files).

---

## PART 2 — Sub-Phase Workability Classification Matrix (`3.1–3.11`)

### `3.1` — Data Directory Architecture & Provenance Manifest Schemas
- **Workability Status:** **`WORKABLE`**
- **Reason:** Zero dependence on unresolved `C4` threshold or `C5` IMD redistribution permissions; uses metadata schemas & local folder hygiene only.
- **Required Inputs:** Approved `C1–C3` identity constants, `access_manifest.json` structure.
- **Available Inputs:** Phase 0 manifest spec, Phase 1 Pydantic v2 (`2.14.4`) runtime.
- **Missing Inputs:** None.
- **Risks:** Overlapping Phase 1 config if modifying `backend/app/core/config.py` unnecessarily (mitigated by isolating under `backend/pipelines/`).
- **Safe Implementation Scope:** Implement `DataDirectoryLayout`, `DatasetManifest`, `ManifestEntry`, `ProvenanceRecord`, and JSON serialization helpers under `backend/pipelines/`.
- **Blocked Implementation Scope:** Writing restricted verification data into public folders or Git-tracked directories.
- **Dependencies:** Phase 1 runtime, `C1–C3` (`APPROVED`).
- **Recommended Next Action:** Implement and unit-test in Priority 1.

### `3.2` — Approved Scope Validators (`C1`, `C2`, `C3`, `t0` Causality & DQ Framework)
- **Workability Status:** **`WORKABLE`**
- **Reason:** `C1`, `C2`, and `C3` are all `APPROVED_BY_PROJECT_OWNER`, locking GEFSv12 Reforecast `00 UTC` `5` members, Leads `1–9` (`03:00–03:00 UTC` lossless), and Indian mainland `4,964`-cell `0.25°` domain.
- **Required Inputs:** `C1`, `C2`, `C3` exact definitions, `t <= t0` inequality rules (`2.3`).
- **Available Inputs:** `0.4`/`0.5` verified specs + `C1–C3` approved contracts.
- **Missing Inputs:** None.
- **Risks:** Silent coercion of `31`-member Operational GEFS or `11`-member Wednesday extended runs if ensemble validator is loose.
- **Safe Implementation Scope:** Strict Pydantic/pure-Python validators rejecting non-`00Z` cycles, `!= 5` core members (`c00, p01..p04`), non-`GEFSv12_reforecast`, Leads `<= 0` or `>= 10`, off-grid lat/lon, non-causal `t_avail > t0`, and clamps `< -0.15 mm`.
- **Blocked Implementation Scope:** Runtime FastAPI endpoint mounting for scoring.
- **Dependencies:** `C1–C3` (`APPROVED`), `2.3`.
- **Recommended Next Action:** Implement and test all positive and negative edge cases in Priority 1.

### `3.3` — Pipeline Interfaces, Adapter Contracts & Reproducibility Foundations
- **Workability Status:** **`WORKABLE`**
- **Reason:** Protocol/ABC interfaces (`ForecastSourceAdapter`, `VerificationSourceAdapter`, `StorageWriterPort`, `CausalFeatureExtractorPort`), structured DQ metrics dataclasses, and deterministic run-context builders depend zero on `C4`/`C5`.
- **Required Inputs:** Phase 1 logging (`castguard.*` logger), `PHASE_2_ARCHITECTURE_REPORT.md` ports.
- **Available Inputs:** `backend/app/core/logging.py`, `2.10` architecture blueprint.
- **Missing Inputs:** None.
- **Risks:** Tight coupling between offline `model_training` verification paths and future causal online features.
- **Safe Implementation Scope:** Abstract Protocol interfaces & structured reproducibility metadata runner capturing Python version, git commit / dirty flag, config digest, and code provenance.
- **Blocked Implementation Scope:** Concrete production ML inference wiring.
- **Dependencies:** `3.1`, `3.2`.
- **Recommended Next Action:** Implement cleanly in Priority 1.

### `3.4` — Source Adapters, Integrity Checksums, Retry Handling & Synthetic Ingestion Fixtures
- **Workability Status:** **`PREPARATION_ONLY`**
- **Reason:** S3/HTTPS URL builders, SHA-256 verification utilities, exponential-backoff retry handlers, and IMD/GEFS contract validators can be built and unit-tested against synthetic/local Phase 0 fixtures, **but live multi-year external IMD bulk ingestion waits for `C5` governance confirmation** (and zero cloud/bulk downloads are permitted in this authorization).
- **Required Inputs:** URL/schema formats from `0.1`/`0.2`, SHA-256 manifest contracts (`3.1`), retry policy.
- **Available Inputs:** `access_manifest.json`, `httpx==0.29.0`, existing Phase 0 local sample files.
- **Missing Inputs:** Formal `C5` multi-year IMD ingestion & derived-storage clearance.
- **Risks:** Accidental bulk download or exposure of restricted IMD cell arrays in logs.
- **Safe Implementation Scope:** Build deterministic `GEFSv12ReforecastAdapter` URL/step planner, checksum verifier, bounded retry wrapper (`FakeHttpTransport` tests), and synthetic GRIB2/NetCDF metadata mocks without executing network downloads.
- **Blocked Implementation Scope:** Executing bulk `2000–2019` downloads from `noaa-gefs-retrospective` or `imdpune.gov.in`.
- **Dependencies:** `3.1–3.3`, `C5` (for live IMD execution).
- **Recommended Next Action:** Implement preparation layer + synthetic retry/checksum/corruption tests.

### `3.5` — Canonical Forecast & Spatial-Temporal Normalization Processors (`AUD-012` Storage Schema)
- **Workability Status:** **`WORKABLE_WITH_LIMITATIONS`**
- **Reason:** Core pure computations (lossless `03:00–03:00 UTC` de-accumulation with `[-0.15, 0) mm` quantization clamp + strict anomaly rejection below `-0.15 mm`, N->S flip + `[206..334, 266..400]` `4,964`-cell masking, multi-year IMD mask-drift detector, and normalized storage record schema separating `event_metadata` + `causal_forecast_cells` from restricted `verification_cells`) are mathematically deterministic and verified in `0.4`–`0.6`. **Limitations:** Multi-year `2000–2019` mask drift cannot be verified locally until `C5`-cleared archives exist, and `pyarrow` is absent from `.venv` so Parquet schema blueprints validate logical column structure rather than writing binary `.parquet` files today.
- **Required Inputs:** `C1–C3` specs, `check_time_alignment` / `check_spatial_alignment` invariants.
- **Available Inputs:** `numpy`, `pandas`, `eccodes`, `netCDF4`, Phase 0 sample (`ind2019_rfp25.nc`).
- **Missing Inputs:** `2000–2018` IMD `.nc`, `pyarrow`/`zarr` wheels, `C5` clearance for writing multi-year processed stores.
- **Risks:** Silently masking or interpolating missing time/space cells (strictly forbidden!).
- **Safe Implementation Scope:** Pure NumPy/Python processors + strict DQ telemetry & normalized schema contracts tested on synthetic arrays and read-only Phase 0 verification invariants.
- **Blocked Implementation Scope:** Generating/committing multi-year `data/processed/` archives.
- **Dependencies:** `3.1`, `3.2`, `C1–C3`, `C5` (for multi-year IMD materialization).
- **Recommended Next Action:** Implement computational processors, mask-drift validator, and DQ checks in Priority 3.

### `3.6` — Issue-Time (`t <= t0`) Causal Feature Interfaces & Anti-Leakage Guards
- **Workability Status:** **`PREPARATION_ONLY`**
- **Reason:** Feature extractor interfaces operating strictly on `C1` `5`-member `00 UTC` inputs (`ens_mean`, `ens_std`, `ens_iqr`, `ens_max`, `ens_min`, `lead_day`, static coords) and hard signature/runtime guards rejecting any observation column (`obs_imd_mm`, `abs_error_*`, `y_bust`, `t_avail > t0`) can be implemented and tested now; production feature datasets await multi-year ingestion (`3.5` + `C5`).
- **Required Inputs:** Causal contract `2.3`, `C1` `5`-member fields.
- **Available Inputs:** `2.3_issue_time_causality_contract.md`.
- **Missing Inputs:** Multi-year causal Parquet store (`C5`-gated ingestion), `C4` target feedback for downstream feature selection studies.
- **Risks:** Leakage via future observation columns or future-fitted scalers.
- **Safe Implementation Scope:** Build typed `CausalFeatureInput`, `CausalFeatureVector`, `compute_causal_ensemble_features()` (pure core stats over `5` members only), and anti-leakage guardrails forbidding observation/future columns.
- **Blocked Implementation Scope:** Production feature matrix materialization over `2000–2019` or scaler fitting on real data.
- **Dependencies:** `2.3`, `3.2`, `3.5`.
- **Recommended Next Action:** Implement safe causal feature interface & negative leakage tests in Priority 4 prep.

### `3.7` — Supervised Bust Labeler (`Y` & Frozen Threshold $\tau$)
- **Workability Status:** **`BLOCKED`**
- **Reason:** Project Owner decision **`C4`** (`T1`/`T2`/`T3` formula and numeric threshold $\tau$) is **`OPEN`**. Part 6 & Part 11 explicitly forbid inventing $\tau$ or producing production BUST labels before `C4` approval.
- **Required Inputs:** Approved `C4` target definition and frozen $\tau$, verified $(F, O)$ store.
- **Available Inputs:** Analysis & selection protocol (`PHASE_2_C4_SCIENTIFIC_RECOMMENDATION.md`).
- **Missing Inputs:** **Project Owner `C4` sign-off**.
- **Risks:** Post-hoc target cherry-picking & leakage if guessed early.
- **Safe Implementation Scope:** Keep production labeler `BLOCKED`; optionally define only an abstract `BustLabelerPort` protocol throwing explicit `BlockedDecisionError("C4_OPEN")` on any unapproved invocation (or leave strictly blocked).
- **Blocked Implementation Scope:** Concrete label computation, production `y_bust` labeling, threshold selection.
- **Dependencies:** **`C4` (`OPEN`)**, `C5`.
- **Recommended Next Action:** Present `PHASE_2_C4_SCIENTIFIC_RECOMMENDATION.md` for Project Owner decision.

### `3.8` — LightGBM Model Training & Purged Chronological Evaluation
- **Workability Status:** **`BLOCKED`**
- **Reason:** Blocked by **`C4`** (no labels), **`C5`** (no multi-year IMD store), sample sufficiency (Phase 0 has `12` correlated events only), and missing `lightgbm`/`scikit-learn` packages.
- **Required Inputs:** Multi-year `2000–2019` causal features (`3.6`), approved `C4` labels (`3.7`), `>= 9`-day chronological splitters.
- **Available Inputs:** Design architecture (`2.10`, `CASTGUARD_ISSUE_TIME_CAUSALITY.md`).
- **Missing Inputs:** `C4`, `C5`, multi-year data, ML dependencies.
- **Risks:** Overfitting or claiming skill on July 2019 sample.
- **Safe Implementation Scope:** **None (strictly blocked)** beyond existing Phase 2 architecture docs.
- **Blocked Implementation Scope:** All ML training, LightGBM fitting, hyperparameter search.
- **Dependencies:** `C4`, `C5`, `3.5`, `3.6`, `3.7`.
- **Recommended Next Action:** Wait for `C4` + `C5` + multi-year ingestion.

### `3.9` — Probability Calibration & OOD / `ABSTAIN` Thresholding
- **Workability Status:** **`BLOCKED`**
- **Reason:** Cannot calibrate `P(BUST)` or fit OOD / `CAUTION` probability cutoffs without trained base models (`3.8`), approved `C4` target, and out-of-sample chronological validation folds (`2.6`, `2.7`).
- **Required Inputs:** Base model predictions (`3.8`), validation fold labels (`3.7`).
- **Available Inputs:** Tri-state priority tree (`2.7`), evaluation metric definitions (Brier/BSS/ECE/PR-AUC).
- **Missing Inputs:** `3.8`, `C4`, `C5`.
- **Risks:** Uncalibrated probabilities masquerading as calibrated `P(BUST)`.
- **Safe Implementation Scope:** **None (`BLOCKED`)** except fail-closed structural `ABSTAIN` gates inside validators (`3.2`).
- **Blocked Implementation Scope:** Isotonic/Platt fitting, numerical `theta_caution`, OOD threshold tuning.
- **Dependencies:** `3.8`, `C4`, `C5`.
- **Recommended Next Action:** Wait for `3.8`.

### `3.10` — Runtime Scoring Engine & Future `/api/v1/replay/*`, `/metadata/contract` Endpoints
- **Workability Status:** **`BLOCKED`**
- **Reason:** While Phase 2 API blueprints exist (`2.10`), exposing runtime scoring endpoints without calibrated model artifacts (`3.9`) violates non-fabrication rules ("Do not claim calibrated P(BUST) without calibration evidence", keep existing Phase 1 endpoints untouched).
- **Required Inputs:** Signed calibrated bundle (`3.9`), frozen `C4`/`C5` policies, Phase 1 FastAPI app.
- **Available Inputs:** Verified Phase 1 FastAPI skeleton (`backend/app/`).
- **Missing Inputs:** `3.8`, `3.9`, `C4`, `C5`.
- **Risks:** Returning mock/synthetic `P(BUST)` or violating Phase 1 stability.
- **Safe Implementation Scope:** Preserve Phase 1 `/api/v1/health` untouched (`0` edits to `backend/app/`).
- **Blocked Implementation Scope:** Adding `/replay/evaluate`, `/metadata/contract`, DB persistence, or UI calls.
- **Dependencies:** `3.8`, `3.9`, `C4`, `C5`.
- **Recommended Next Action:** Keep Phase 1 intact until `3.8`/`3.9` complete.

### `3.11` — Restricted Multi-Year Bulk Ingestion, External Deployment, DB/UI & Excluded Scope
- **Workability Status:** **`BLOCKED`** *(Restricted multi-year IMD ops / DB / UI / Cloud)* & **`NOT_APPLICABLE`** *(Excluded MVP scope under `C1–C3 Option A`)*
- **Reason:** Bulk IMD download/persistence requires **`C5`** licensing/governance disposition (`C5 = OPEN`); DB/UI/cloud deployment are downstream post-MVP phases; meanwhile **Operational 31-member GEFS (`C1` Option B), Lead Days `10–16` `0.50°` hybrid (`C2` Option B), Transboundary basins & `GPM IMERG` + Earthdata Login (`C3` Option C)** are explicitly **`NOT_APPLICABLE`** under approved `C1–C3 Option A`.
- **Required Inputs:** `C5` approval (`Option A` vs `Option B` + commercial licensing for external deployment).
- **Available Inputs:** `.gitignore` protections, `PHASE_2_C5_DATA_GOVERNANCE_RECOMMENDATION.md`.
- **Missing Inputs:** Project Owner **`C5`** decision & external license agreements.
- **Risks:** Unauthorized redistribution of IMD data or silent scope creep past `C1–C3`.
- **Safe Implementation Scope:** None beyond maintaining `.gitignore` protections and explicit `NOT_APPLICABLE` guards in `3.2`.
- **Blocked / Not Applicable Implementation Scope:** Live bulk IMD pulls, cloud deployment, database provisioning, UI building, and all `C1–C3` excluded variants.
- **Dependencies:** `C5` (`OPEN`), `C1–C3` permanent boundaries.
- **Recommended Next Action:** Await `C5` decision and enforce permanent exclusions cleanly.
