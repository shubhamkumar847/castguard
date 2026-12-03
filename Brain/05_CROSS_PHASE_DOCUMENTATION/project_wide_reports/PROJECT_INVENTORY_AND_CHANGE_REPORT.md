# CASTGUARD — Project Inventory and Change Report

**Inspection Timestamp (Local):** `2026-12-02 16:05 IST`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Total Pre-Audit Non-Venv Files:** **`83`** across **`19`** directories (plus `.venv/`, `__pycache__/`, `.pytest_cache/`)

---

## 1. Directory Inventory (`19` Non-Venv Directories Prior to Current Audit Folder)

- Root (`D:\Jalpaiguri Hackathon`)
- [audit](file:///D:/Jalpaiguri%20Hackathon/audit) &rarr; [audit/phase_00_independent_verification](file:///D:/Jalpaiguri%20Hackathon/audit/phase_00_independent_verification)
- [backend](file:///D:/Jalpaiguri%20Hackathon/backend) &rarr; `docs/phase_00_data_feasibility`, `model_training/scripts`, `model_training/tests`
- [data](file:///D:/Jalpaiguri%20Hackathon/data) &rarr; `interim/phase0` *(empty)*, `processed/phase0`, `raw/phase0_samples/{gefsv12_reforecast, imd_rainfall}`, `reports/phase0`

*(New folder created strictly for this read-only audit: [audit/comprehensive_project_verification](file:///D:/Jalpaiguri%20Hackathon/audit/comprehensive_project_verification) containing 10 deliverables.)*

---

## 2. Functional Category Breakdown (`83` Existing Files)

| Functional Component | File Count | Observed State | Notes |
|---|---:|---|---|
| **Root Config & Proposals** | 3 | Present (`2` docs + `.gitignore`) | [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) (`257 B`), [CASTGUARD_HexArk_v2  final 2026.pdf](file:///D:/Jalpaiguri%20Hackathon/CASTGUARD_HexArk_v2%20%20final%202026.pdf) (`507,350 B`), [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md) (`6,648 B`) |
| **Phase 1 Pre-Execution Gate Reports** | 2 | Present (Gate Blocked) | [PHASE_1_PRE_EXECUTION_INVENTORY.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/inventory/PHASE_1_PRE_EXECUTION_INVENTORY.md) (`18,582 B`), [PHASE_1_READINESS_AND_BLOCKER_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/inventory/PHASE_1_READINESS_AND_BLOCKER_REPORT.md) (`10,018 B`) |
| **Prior Phase 0 Audit (`phase_00_independent_verification/`)** | 7 | Present (`VERIFIED WITH LIMITATIONS`) | Master report, JSON summary, matrix, scientific validation, test/repro, issue register, mod plan |
| **Phase 0 Brain & Docs (`backend/`)** | 8 | Present (`0.1`–`0.7` + Brain) | [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) (`6,074 B`), `0.1`–`0.7` markdown files |
| **Data Ingestion / Scientific Scripts (`scripts/`)** | 4 | Present & Functional (`rc=0`) | `inspect_phase0_samples.py`, `check_time_alignment.py`, `check_spatial_alignment.py`, `generate_matched_samples.py` |
| **Automated Tests (`tests/`)** | 4 | Present (`10` tests pass) | `test_phase0_inspection.py` (5), `test_phase0_time_alignment.py` (2), `test_phase0_spatial_alignment.py` (2), `test_phase0_matched_samples.py` (1) |
| **Raw Sample Datasets (`data/raw/phase0_samples/`)** | 47 | Present (`252,177,001 B`) | `1` NetCDF (`ind2019_rfp25.nc`, `25,431,832 B`), `23` `.grib2`, `22` manifest `.idx`, `1` untracked `cfgrib` `.5b7b6.idx` (`8,612 B`) |
| **Phase 0 Reports (`data/reports/phase0/`)** | 6 | Present (`1` manifest duplicate) | `access_manifest.json` (`47` entries for `46` unique files), 4 JSON reports, `excluded_cases.csv` |
| **Generated Processed Datasets (`data/processed/phase0/`)** | 2 | Present (`59,568` matched rows) | `matched_cases.csv` (`32,637,049 B`), `matched_events_summary.csv` (`2,242 B`) |
| **Phase 1 Backend / FastAPI / Pydantic / DB / ML / Frontend** | **0** | **NOT PRESENT** | Zero application, API, DB, ML training, calibration, or React/TypeScript files exist |
| **Dependency Manifests, Git Repo, Secret Env Files** | **0** | **NOT PRESENT** | No `requirements.txt`, `pyproject.toml`, `setup.py`, `.env`, `.env.example`, or `.git/` |
| **Authoritative Roadmap Docs (`Master Plan v2` / `Roadmap v1`)** | **0** | **MISSING BLOCKER** | `CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` absent |

---

## 3. Workspace Comparison & Change Analysis vs Previous Inventories

Comparing the workspace at `16:05 IST` against:
- **Baseline A:** [PHASE_0_AUDIT_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/audit/phase_00_independent_verification/PHASE_0_AUDIT_SUMMARY.json) & [PHASE_0_INDEPENDENT_AUDIT_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/PHASE_0_INDEPENDENT_AUDIT_REPORT.md) (`74` pre-audit files + `7` audit files = `81` files)
- **Baseline B:** [PHASE_1_PRE_EXECUTION_INVENTORY.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/inventory/PHASE_1_PRE_EXECUTION_INVENTORY.md) (`81` pre-existing files + `2` root Phase 1 blocker reports = `83` files)

| Change Category | Observed Items | Details |
|---|---|---|
| **Newly Created Files Since Phase 0 Core (`0.1–0.7`)** | `9` files before current audit + `10` deliverables here | `7` files in `audit/phase_00_independent_verification/`; `2` root files (`PHASE_1_PRE_EXECUTION_INVENTORY.md`, `PHASE_1_READINESS_AND_BLOCKER_REPORT.md`); `10` new files in `audit/comprehensive_project_verification/` |
| **Modified Original Files** | **0** | Zero Phase 0 scripts, tests, docs, datasets, `.gitignore`, or `backend_brain.md` files were modified |
| **Deleted or Renamed Files** | **0** | Zero deletions or renames |
| **Duplicate Files / Duplicate Entries** | `1` manifest duplicate | `data\raw\phase0_samples\gefsv12_reforecast\Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` appears twice in `access_manifest.json` (inflating bytes by `5,962 B`) |
| **Orphaned / Empty Directories** | `1` empty dir (`data/interim/phase0/`) | Intentionally unused in Phase 0 |
| **Untracked / Temporary Residual Artifacts** | `1` untracked raw sidecar + VCS inert | `Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` (`8,612 B`) created by `cfgrib`; no `.git` exists so all `83` pre-audit files + new audit folder are non-Git |
| **Missing Required Authoritative Files** | `2` roadmap docs, `requirements.txt`/`pyproject.toml`, `.env.example`, `.git` | `CASTGUARD_Revised_Master_Plan_v2.md`, `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`, dependency manifest, and Git repo absent |

---

## 4. Python Environment Inventory (`.venv`)

- **Python Version:** `3.11.9` (`D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe`)
- **`pip check`:** Exit code `0` (`No broken requirements found.`)
- **Installed Packages (`24`):** `attrs==26.1.0`, `certifi==2026.11.20`, `cffi==2.1.1`, `cfgrib==0.9.15.1`, `cftime==1.6.6.1`, `click==8.5.1`, `colorama==0.4.6`, `eccodes==2.50.1`, `findlibs==0.1.5`, `iniconfig==2.3.1`, `netCDF4==1.7.5.1.post1`, `numpy==2.4.6`, `packaging==26.4`, `pandas==3.1.2`, `pip==24.0`, `pluggy==1.7.0`, `pycparser==3.12`, `Pygments==2.21.0`, `pytest==9.2.0`, `python-dateutil==4.0.0`, `scipy==1.17.1`, `setuptools==65.5.0`, `tzdata==2026.6`, `xarray==2026.9.0`.
- **Missing Application Dependencies:** `fastapi`, `uvicorn`, `pydantic`, `scikit-learn`, `lightgbm`, HTTP client/database drivers.
