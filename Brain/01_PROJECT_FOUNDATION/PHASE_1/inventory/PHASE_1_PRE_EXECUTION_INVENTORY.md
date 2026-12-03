# CASTGUARD — Phase 1 Pre-Execution Inventory

**Audit Timestamp (Local):** `2026-12-02 15:55 IST`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Scope:** Pre-execution inventory per Phase 1 Master Prompt Section 3 (A–C)  
**Pre-Execution Gate Status:** **BLOCKED — Phase 1 Implementation Not Started**

---

## 1. Existing Files and Directories

A non-destructive walk of `D:\Jalpaiguri Hackathon` (excluding `.venv/`, `__pycache__/`, and `.pytest_cache/`) verified **19 non-venv directories** and **81 non-venv files** present prior to Phase 1 execution:

### 1.1 Directories (`19`)
- [audit](file:///D:/Jalpaiguri%20Hackathon/audit)
- [audit/phase_00_independent_verification](file:///D:/Jalpaiguri%20Hackathon/audit/phase_00_independent_verification)
- [backend](file:///D:/Jalpaiguri%20Hackathon/backend)
- [backend/docs](file:///D:/Jalpaiguri%20Hackathon/backend/docs)
- [backend/docs/phase_00_data_feasibility](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases)
- [backend/model_training](file:///D:/Jalpaiguri%20Hackathon/backend/model_training)
- [backend/model_training/scripts](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts)
- [backend/model_training/tests](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests)
- [data](file:///D:/Jalpaiguri%20Hackathon/data)
- [data/interim](file:///D:/Jalpaiguri%20Hackathon/data/interim)
- [data/interim/phase0](file:///D:/Jalpaiguri%20Hackathon/data/interim/phase0)
- [data/processed](file:///D:/Jalpaiguri%20Hackathon/data/processed)
- [data/processed/phase0](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0)
- [data/raw](file:///D:/Jalpaiguri%20Hackathon/data/raw)
- [data/raw/phase0_samples](file:///D:/Jalpaiguri%20Hackathon/data/raw/phase0_samples)
- [data/raw/phase0_samples/gefsv12_reforecast](file:///D:/Jalpaiguri%20Hackathon/data/raw/phase0_samples/gefsv12_reforecast)
- [data/raw/phase0_samples/imd_rainfall](file:///D:/Jalpaiguri%20Hackathon/data/raw/phase0_samples/imd_rainfall)
- [data/reports](file:///D:/Jalpaiguri%20Hackathon/data/reports)
- [data/reports/phase0](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0)

### 1.2 Root Files (`3`)
| File | Size (Bytes) | Role |
|---|---:|---|
| [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) | 257 | Repository ignore rules (data/cache/.venv) |
| [CASTGUARD_HexArk_v2  final 2026.pdf](file:///D:/Jalpaiguri%20Hackathon/CASTGUARD_HexArk_v2%20%20final%202026.pdf) | 507,350 | Architecture / project overview deck |
| [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md) | 6,648 | Phase 0 final feasibility summary |

---

## 2. Existing Phase 0 Artifacts (`78` files across `audit/`, `backend/`, `data/`)

### 2.1 Master Tracker & Phase 0 Sub-phase Documentation (`8` files)
| File | Size (Bytes) | Current Recorded Status |
|---|---:|---|
| [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) | 6,074 | `Phase 0`: `BLOCKED`, `Phase 1+`: `TODO` |
| [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md) | 23,329 | `DONE` |
| [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md) | 8,932 | `DONE` |
| [0.3_data_structure_inspection.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.3_data_structure_inspection.md) | 9,958 | `DONE` |
| [0.4_time_alignment_check.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.4_time_alignment_check.md) | 8,031 | `DONE` |
| [0.5_spatial_alignment_check.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.5_spatial_alignment_check.md) | 9,971 | `DONE` |
| [0.6_matched_sample_generation.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.6_matched_sample_generation.md) | 9,349 | `DONE` |
| [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) | 14,813 | `BLOCKED` (`CONDITIONAL GO`, awaiting `C1–C5` approval) |

### 2.2 Phase 0 Scripts & Unit Tests (`8` files)
| File | Size (Bytes) | Type |
|---|---:|---|
| [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py) | 14,385 | Phase 0.3 structure inspection script |
| [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py) | 17,322 | Phase 0.4 issue-time causality & accumulation script |
| [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py) | 14,563 | Phase 0.5 India grid subset & land-mask alignment script |
| [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py) | 21,767 | Phase 0.6 matched sample builder |
| [test_phase0_inspection.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_inspection.py) | 1,910 | Phase 0.3 tests (5 test functions) |
| [test_phase0_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_time_alignment.py) | 2,961 | Phase 0.4 tests (2 test functions) |
| [test_phase0_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_spatial_alignment.py) | 1,676 | Phase 0.5 tests (2 test functions) |
| [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py) | 4,292 | Phase 0.6 test (1 test function) |

### 2.3 Phase 0 Independent Audit Documents (`7` files)
| File | Size (Bytes) | Purpose |
|---|---:|---|
| [PHASE_0_INDEPENDENT_AUDIT_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/PHASE_0_INDEPENDENT_AUDIT_REPORT.md) | 11,037 | Master independent audit verdict (`NO-PROCEED TO PHASE 1`) |
| [PHASE_0_AUDIT_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/audit/phase_00_independent_verification/PHASE_0_AUDIT_SUMMARY.json) | 4,605 | Machine-readable gate & count summary |
| [SUBPHASE_VERIFICATION_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/SUBPHASE_VERIFICATION_MATRIX.md) | 8,884 | Sub-phase `0.1–0.7` evidence verification |
| [SCIENTIFIC_VALIDATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/SCIENTIFIC_VALIDATION_REPORT.md) | 11,299 | Causality, units, grid, and episteme review |
| [TEST_AND_REPRODUCIBILITY_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/TEST_AND_REPRODUCIBILITY_REPORT.md) | 7,285 | Reproducibility and pytest audit |
| [ISSUE_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/ISSUE_REGISTER.md) | 24,475 | Issue tracker (`AUD-001` through `AUD-012`) |
| [RECOMMENDED_MODIFICATION_PLAN.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/RECOMMENDED_MODIFICATION_PLAN.md) | 11,458 | Prioritized remediation plan (`MOD-001`–`MOD-011`) |

### 2.4 Phase 0 Raw, Report, and Processed Data (`55` files)
- **Raw samples ([data/raw/phase0_samples](file:///D:/Jalpaiguri%20Hackathon/data/raw/phase0_samples)):** **47 files** totaling **252,177,001 bytes**:
  - `1` IMD NetCDF file (`ind2019_rfp25.nc`, `25,431,832` bytes under `imd_rainfall/`)
  - `23` GEFSv12 `.grib2` files under `gefsv12_reforecast/`
  - `23` `.idx` files physically on disk under `gefsv12_reforecast/` (`22` manifest-tracked `.idx` files + `1` untracked `cfgrib`-generated sidecar `Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` of `8,612` bytes, noted in `AUD-005`)
- **Interim data ([data/interim/phase0](file:///D:/Jalpaiguri%20Hackathon/data/interim/phase0)):** `0` files (empty directory).
- **Phase 0 reports ([data/reports/phase0](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0)) — `6` files:**
  - [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) (`40,442` bytes; `47` list entries covering `46` unique files due to 1 duplicate entry per `AUD-005`)
  - [structure_inspection_summary.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/structure_inspection_summary.json) (`50,863` bytes)
  - [time_alignment_report.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/time_alignment_report.json) (`29,044` bytes)
  - [spatial_alignment_report.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/spatial_alignment_report.json) (`2,792` bytes)
  - [matched_samples_dq_summary.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/matched_samples_dq_summary.json) (`1,831` bytes)
  - [excluded_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/excluded_cases.csv) (`11,044` bytes)
- **Processed Phase 0 samples ([data/processed/phase0](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0)) — `2` files:**
  - [matched_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_cases.csv) (`32,637,049` bytes; `59,568` matched grid-cell rows across `12` events)
  - [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv) (`2,242` bytes; `12` event rows)

---

## 3. Existing Phase 1 Artifacts

**None (`0` files and `0` directories).**  
No `backend/app/`, `backend/api/`, `backend/core/`, `backend/schemas/`, `backend/services/`, `backend/tests/`, `backend/docs/phase_01_*`, or Phase 1 scripts/configurations exist anywhere in the workspace.

---

## 4. Already Completed Phase 1 Tasks

**None (`0` of `10` sub-phases).**  
In [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md), `Phase 1+` is recorded as `TODO`.

---

## 5. Incomplete / Blocked Phase 1 Tasks

- **Sub-phases `1.1` through `1.10` (all `10` sub-phases):** Incomplete, unstarted, and **BLOCKED**.
- **Critical Specification Gap:** The approved roadmap documents referenced in Section 3A and Section 5 (`CASTGUARD_Revised_Master_Plan_v2.md` and `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`) do **not** exist in the workspace (`exists=False`). Per Section 5, exact sub-phase names, objectives, dependencies, inputs, and outputs for `1.1–1.10` must be retrieved from the approved Backend Execution Roadmap and must not be invented.

---

## 6. Existing Dependencies & Python Environment

- **Interpreter:** `D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe` (**Python `3.11.9`**)
- **Dependency Manifest Files:** `requirements.txt` (`exists=False`), `pyproject.toml` (`exists=False`), `setup.py` (`exists=False`).
- **Installed Packages (`24` total verified via `pip list`):**
  - Core scientific / weather parsing stack: `eccodes==2.50.1`, `cfgrib==0.9.15.1`, `netCDF4==1.7.5.1.post1`, `xarray==2026.9.0`, `cftime==1.6.6.1`, `numpy==2.4.6`, `pandas==3.1.2`, `scipy==1.17.1`, `findlibs==0.1.5`
  - Testing & CLI utilities: `pytest==9.2.0`, `iniconfig==2.3.1`, `pluggy==1.7.0`, `click==8.5.1`, `colorama==0.4.6`, `Pygments==2.21.0`
  - Support libraries: `attrs==26.1.0`, `certifi==2026.11.20`, `cffi==2.1.1`, `packaging==26.4`, `pip==24.0`, `pycparser==3.12`, `python-dateutil==4.0.0`, `setuptools==65.5.0`, `tzdata==2026.6`
- **Backend / ML Stack Gap:** None of the backend application or modeling packages (`fastapi`, `uvicorn`, `pydantic`, `scikit-learn`, `lightgbm`, database drivers, structured logging libraries) are currently installed in `.venv`.
- **Current Regression Suite Status (verified in this session):**
  - Command: `& "D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe" -B -m pytest "D:\Jalpaiguri Hackathon\backend\model_training\tests" -v`
  - Result: **`10 passed in 67.43s (0:01:07)`** (`exit code 0`). Note that `C:\` free space at runtime was `9.54 GB` (up from `0.02 GB` during the prior audit's failed run), while the underlying `AUD-001` heavy temp-write behavior (`~65.3 MB` per run) remains unchanged in code.

---

## 7. Existing Configurations & Security / VCS State

- **Git Status:** `git -C "D:\Jalpaiguri Hackathon" status` exited with code `128` (`fatal: not a git repository`). No `.git` directory exists, meaning [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) rules are currently inert.
- **Ignore Coverage ([.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore)):** Ignores `data/raw/`, `data/interim/`, `data/processed/phase0/matched_cases.csv`, `*.grib2`, `*.nc`, `*.grd`, `*.idx`, `__pycache__/`, `*.py[cod]`, `.venv/`, `.pytest_cache/`. Does **not** exclude `.env` or `*.env` files, and does **not** exclude `data/processed/phase0/matched_events_summary.csv`.
- **Environment Files:** Neither `.env` nor `.env.example` exists in the workspace root.
- **Process Environment Variables:** Read-only key-name inspection (`CASTGUARD`, `NASA`, `EARTHDATA`, `IMD`, `DATABASE`, `SECRET`, `TOKEN`, `API_KEY`, `OPENAI`, `GEMINI`) found only host/tool variables (`ANTIGRAVITY_CSRF_TOKEN`, `NVIDIA_API_KEY`) and **zero** CASTGUARD application, database, NASA Earthdata, or IMD configuration variables.
- **Host Disk Space:** `C:\` `9.54 GB` free / `228.26 GB` total; `D:\` `48.44 GB` free / `246.45 GB` total.

---

## 8. Missing Infrastructure Components

Before or during Phase 1 (once authorized and specified by the missing approved roadmap), the project lacks:
1. **Approved Planning & Contract Documents:** `CASTGUARD_Revised_Master_Plan_v2.md` and `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` (defining sub-phases `1.1–1.10`, approved database technology, and approved API contract).
2. **Dependency & Packaging Manifest:** `requirements.txt` and/or `pyproject.toml` pinning `eccodes==2.50.1` and backend runtime dependencies.
3. **Version Control & Secrets Hygiene:** Initialized Git repository, `.env*` rules in `.gitignore`, and placeholder `.env.example`.
4. **Backend Application Foundation:** Application entry point, configuration loader, API router structure, Pydantic schemas, service layer, approved database connection layer (if required by roadmap), structured logging, error handlers, health/status endpoint, and backend/API automated tests.

---

## 9. Potential Conflicts & Technical Risks

| Risk / Conflict | Source | Impact on Phase 1 |
|---|---|---|
| Missing Roadmap (`1.1–1.10`) & API/DB Contract | Absent master plan / roadmap files | Creating any backend structure or API routes now risks inventing unapproved sub-phases, endpoints, or storage technologies (violates Sections 5 & 6). |
| Low-Space Temp Failure Hazard | `AUD-001` (`test_phase0_matched_samples.py`) | Passed today (`9.54 GB` free on `C:\`), but remains fragile on tight system drives because determinism test re-generates `~65.3 MB` inside `tmp_path` (`%TEMP%`). |
| Inert `.gitignore` & Missing `.env*` Exclusion | `AUD-002`, `AUD-008` | Without `git init` and `.env*` patterns, IMD-restricted data or future credentials risk accidental commit once VCS is initialized. |
| Manifest & Sidecar Mismatch | `AUD-005` | `access_manifest.json` lists 47 entries for 46 unique files, while disk has 47 files including untracked `.5b7b6.idx`. |
| Operational Multi-Cycle Assumptions | `AUD-006` | `check_time_alignment.py` uses `req_end_h // 24` and lacks uniform `issue_utc`/member assertions—incompatible with `06/12/18 UTC` operational GEFSv12 if selected in `C1`. |
| Storage Scaling Bottleneck | `AUD-012` | Copying `matched_cases.csv` schema (`~550 B/row`) into multi-year Phase 1 ingestion (`~326M` rows) would consume `~180 GB`. |

---

## 10. Files Requiring Modification Prior to Phase 1 (Audit Remediation Backlog)

No files were modified during this pre-execution audit. Per [ISSUE_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/ISSUE_REGISTER.md) and [RECOMMENDED_MODIFICATION_PLAN.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/RECOMMENDED_MODIFICATION_PLAN.md), the following items require remediation or Project Owner resolution before Phase 1 starts:

- **Code & Test Remediation:**
  - [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py) (`AUD-001` subsetting parameter or lightweight test support, `AUD-006` India-valid quantization counts, `AUD-009` uniform lead window reporting)
  - [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py), [test_phase0_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_time_alignment.py), [test_phase0_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_spatial_alignment.py) (`AUD-001`, `AUD-007`)
  - [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py), [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py), [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py) (`AUD-006`, `AUD-011`)
- **Data Manifest & Cleanup:**
  - [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) and untracked `data/raw/phase0_samples/gefsv12_reforecast/Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` (`AUD-005`)
- **Configuration & Repository Setup (New Files Required):**
  - [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) (`AUD-008` `.env` / `*.env`), plus new `.env.example`, `requirements.txt` / `pyproject.toml`, and `git init` (`AUD-002`)
- **Documentation & Sign-Off Updates:**
  - [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) (`AUD-004`, `AUD-010`, Phase 0 approval status)
  - [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) (`AUD-003`, `AUD-005`, `AUD-009`, `C1–C5` decisions)
  - [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md), [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md), [0.6_matched_sample_generation.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.6_matched_sample_generation.md), and [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md) (`AUD-005`, `AUD-009`, `AUD-010`)
