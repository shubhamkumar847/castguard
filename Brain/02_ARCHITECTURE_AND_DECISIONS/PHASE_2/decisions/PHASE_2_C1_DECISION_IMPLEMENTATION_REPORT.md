# CASTGUARD — Phase 2 C1 Project Owner Decision Implementation Report

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Date:** `2026-12-02`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Scope:** Recording Project Owner decision **`C1 = Option A` (`APPROVED_BY_PROJECT_OWNER`)** across Phase 2 documentation cleanly without starting Phase 3 or modifying Phase 0/Phase 1 code.

---

## 1. Selected Decision & Rationale

- **Decision ID:** `C1`
- **Decision:** Forecast Archive & Ensemble Members
- **Selected Option:** **`Option A`**
- **Status:** **`APPROVED_BY_PROJECT_OWNER`**
- **Selected Baseline:** **GEFSv12 Reforecast (`noaa-gefs-retrospective`), `2000–2019`, `00 UTC`, `5` members (`c00`, `p01..p04`)**

### Recorded Rationale
1. A consistent historical forecast archive (`2000–2019`) is selected for the MVP baseline.
2. The baseline avoids mixing different ensemble sizes in a single unstratified probability calculation.
3. The `5`-member ensemble (`c00`, `p01..p04`) must remain explicitly identified in all relevant metadata and processing contracts.
4. No claim of calibrated probability or demonstrated ML skill is permitted solely because `C1` is approved.

### Binding Ensemble Integrity Constraints Recorded
1. The `5`-member Reforecast ensemble must **not** be silently mixed with the `31`-member Operational GEFS ensemble (`noaa-gefs-pds`).
2. Any future Operational GEFS integration must be separately identified and stratified.
3. Ensemble size (`n_members = 5`) and forecast product identity (`GEFSv12_reforecast`) must be retained in provenance and dataset metadata.
4. Probability calibration must be evaluated separately if a different ensemble product is introduced.

---

## 2. Before / After Decision Status

| Decision / Issue ID | Topic | Previous Status | New Status (`2026-12-02`) | Blocks Phase 3? |
|---|---|---|---|---|
| **`C1`** | Forecast Archive & Ensemble Members | `OPEN` | **`APPROVED_BY_PROJECT_OWNER`** *(Option A)* | **No (Resolved)** |
| **`C2`** | Lead Horizon Cap | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`C3`** | Spatial Domain & Basins | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`C4`** | Bust Target & Numeric Threshold $\tau$ | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`C5`** | IMD Data Governance | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`AUD-013`** | Missing External Planning Docs (`CASTGUARD_Revised_Master_Plan_v2.md`, `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`) | `UNRESOLVED` | **`UNRESOLVED`** *(Unchanged)* | **YES** |

---

## 3. Files Created or Modified

### Created
- [PHASE_2_C1_DECISION_IMPLEMENTATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/decisions/PHASE_2_C1_DECISION_IMPLEMENTATION_REPORT.md) *(this report)*

### Updated (`C1`-Dependent Sections Only)
- [PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/decisions/PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md)
- [2.1_mvp_scope_and_requirements.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.1_mvp_scope_and_requirements.md)
- [2.2_forecast_product_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.2_forecast_product_contract.md)
- [2.6_probability_semantics.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.6_probability_semantics.md)
- [2.11_mvp_acceptance_and_phase3_readiness.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.11_mvp_acceptance_and_phase3_readiness.md)
- [PHASE_2_DEPENDENCY_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/dependency_matrices/PHASE_2_DEPENDENCY_MATRIX.md)
- [PHASE_2_SCIENTIFIC_CONTRACT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/PHASE_2_SCIENTIFIC_CONTRACT.md)
- [PHASE_2_PHASE3_READINESS_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/approvals/PHASE_2_PHASE3_READINESS_REPORT.md)
- [PHASE_2_FINAL_VERIFICATION_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/reports/PHASE_2_FINAL_VERIFICATION_MATRIX.md)
- [PHASE_2_FINAL_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_2_FINAL_SUMMARY.json)
- [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

### Untouched
- Zero modifications to `backend/app/`, `backend/tests/`, `backend/model_training/`, `data/`, `.venv/`, or Phase 0/Phase 1 closure files.

---

## 4. Verification Results

Executed cleanly after all final edits:
- **Decision & Contract Consistency Check:** Verified `C1` marked `APPROVED_BY_PROJECT_OWNER` (`Option A`: GEFSv12 Reforecast, `2000–2019`, `00 UTC`, `5` members), `C2–C5` preserved `OPEN`, and `AUD-013` preserved `UNRESOLVED`.
- **JSON & Markdown Link Integrity Check:** Verified `PHASE_2_FINAL_SUMMARY.json` parses cleanly and all `file:///` Markdown links across Phase 2 documents + `backend_brain.md` resolve with `0` broken links.
- **Preserved Regression Suite (`pytest` + `pip check`):** Combined Phase 1 (`20`) + Phase 0 (`23`) suite passed (`43 passed, 1 warning`) and `pip check` returned `rc=0`.
- **Git Hygiene (`git status --short`):** Verified zero `.env`, raw/processed IMD/GEFS datasets, or backup files exposed.

---

## 5. Remaining Open Decisions & Scope Confirmation

- **Remaining Open Project Owner Decisions:** **`C2`** (Lead Horizon Cap), **`C3`** (Spatial Domain & Basins), **`C4`** (Bust Target & Numeric Threshold $\tau$), **`C5`** (IMD Governance), plus **`AUD-013`** disposition.
- **Phase 3 Confirmation:** **Phase 3 was NOT started.** Zero data downloads, ingestion pipelines, causal feature code, LightGBM training, calibration, or scoring endpoints were created, and Phase 3 readiness remains **`BLOCKED`**.
