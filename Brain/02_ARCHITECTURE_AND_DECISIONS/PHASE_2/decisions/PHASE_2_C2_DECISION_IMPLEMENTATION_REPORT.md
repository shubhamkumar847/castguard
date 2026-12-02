# CASTGUARD — Phase 2 C2 Project Owner Decision Implementation Report

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Date:** `2026-12-02`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Scope:** Recording Project Owner decision **`C2 = Option A` (`APPROVED_BY_PROJECT_OWNER`)** across Phase 2 documentation cleanly while preserving `C1 = Option A`, keeping `C3–C5` and `AUD-013` open, and NOT starting Phase 3.

---

## 1. Approved C2 Decision & Rationale

- **Decision ID:** `C2`
- **Decision Name:** Lead Horizon Cap
- **Selected Option:** **`OPTION A`**
- **Status:** **`APPROVED_BY_PROJECT_OWNER`**
- **Approved Contract:**
  - **Forecast Lead Days:** **`1–9` days** (`003–219 h` after `00 UTC` initialization)
  - **Temporal Matching:** Exact **`03:00–03:00 UTC`** (`08:30–08:30 IST`)
  - **Matching Policy:** **Lossless** *(zero temporal interpolation, approximate matching, or undocumented fallback behavior)*
  - **Forecast Horizon Beyond Day 9:** **OUT OF SCOPE** for initial MVP baseline
  - **`10–16`-Day `0.50°` Hybrid Approach:** **NOT selected** for initial MVP
- **Preserved `C1` Decision:** `GEFSv12 Reforecast`, `2000–2019`, `00 UTC`, `5` ensemble members (`c00`, `p01..p04`), **`APPROVED_BY_PROJECT_OWNER`**.

### Decision Rationale
1. A bounded `1–9`-day forecast horizon is selected for the initial MVP.
2. Exact `03:00–03:00 UTC` matching avoids introducing an undocumented temporal approximation.
3. Forecasts beyond Day `9` are outside the initial MVP scope.
4. The `10–16`-day `0.50°` hybrid approach is not selected.
5. `C2` approval does not establish model skill, calibration quality, or forecast reliability.

### Ambiguity Preservation Note
- Exact `03:00–03:00 UTC` matching is unambiguous against IMD's daily NetCDF grid (`indYYYY_rfp25.nc`). Should **`C3`** later select `Option C` (satellite/gauge hybrid `GPM IMERG`), the `03:00–03:00 UTC` accumulation convention for half-hourly granules remains explicitly flagged for `C3`-stage resolution without silently substituting a `00:00–00:00 UTC` average.

---

## 2. Previous vs. Updated Decision & Sub-Phase Statuses

| ID | Topic / Scope | Previous Status | Updated Status (`2026-12-02`) | Blocks Phase 3? |
|---|---|---|---|---|
| **`C1`** | Forecast Archive & Ensemble Members (`Option A`) | `APPROVED_BY_PROJECT_OWNER` | **`APPROVED_BY_PROJECT_OWNER`** *(Preserved)* | **NO (Resolved)** |
| **`C2`** | Lead Horizon Cap (`Option A`: Days `1–9`, `03:00–03:00 UTC` lossless) | `OPEN` | **`APPROVED_BY_PROJECT_OWNER`** | **NO (Resolved)** |
| **`C3`** | Spatial Domain & Basins | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`C4`** | Bust Target & Numeric Threshold $\tau$ | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`C5`** | IMD Data Governance | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`AUD-013`** | Missing External Planning Docs (`CASTGUARD_Revised_Master_Plan_v2.md`, `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`) | `UNRESOLVED` | **`UNRESOLVED`** *(Unchanged)* | **YES** |
| **`2.2`** | Forecast Product Contract (`C1` & `C2` dependencies) | `BLOCKED` | **`DONE`** *(Both `C1` & `C2` approved)* | **NO** |
| **`2.8`** | Spatial & Temporal Scope (`C2` & `C3` dependencies) | `BLOCKED` | **`BLOCKED`** *(C2 done; awaits `C3`)* | **YES (`C3`)** |

---

## 3. Files Modified & Created

### Created
- [PHASE_2_C2_DECISION_IMPLEMENTATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/decisions/PHASE_2_C2_DECISION_IMPLEMENTATION_REPORT.md) *(this report)*

### Modified (`C2`-Dependent Sections Only)
- [PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/decisions/PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md)
- [2.1_mvp_scope_and_requirements.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.1_mvp_scope_and_requirements.md)
- [2.2_forecast_product_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.2_forecast_product_contract.md)
- [2.8_spatial_temporal_scope.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.8_spatial_temporal_scope.md)
- [2.11_mvp_acceptance_and_phase3_readiness.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.11_mvp_acceptance_and_phase3_readiness.md)
- [PHASE_2_DEPENDENCY_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/dependency_matrices/PHASE_2_DEPENDENCY_MATRIX.md)
- [PHASE_2_SCIENTIFIC_CONTRACT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/PHASE_2_SCIENTIFIC_CONTRACT.md)
- [PHASE_2_PHASE3_READINESS_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/approvals/PHASE_2_PHASE3_READINESS_REPORT.md)
- [PHASE_2_FINAL_VERIFICATION_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/reports/PHASE_2_FINAL_VERIFICATION_MATRIX.md)
- [PHASE_2_FINAL_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_2_FINAL_SUMMARY.json)
- [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

---

## 4. Verification Commands & Observed Results

Executed cleanly using `D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe`:
- **Consistency & JSON Validation (`verify_c2_update.py`):**
  - `C1_C2_APPROVED_AND_C3_C5_OPEN_OK open= ['C3', 'C4', 'C5']` (`C1 = Option A` and `C2 = Option A` verified `APPROVED_BY_PROJECT_OWNER`; `2.2` verified `DONE`; `2.8` & `phase_3_ready` verified `BLOCKED`/`false`).
  - `AUD013_ABSENCE_VERIFIED` (`CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` confirmed absent and unfabricated).
  - `LINKS_OK checked=216 broken=0` (`0` broken `file:///` Markdown links across `backend_brain.md`, `backend/docs/phase_02_scientific_contract/*.md`, `docs/architecture/*.md`, and `PHASE_2_*.md`).
- **Environment Check (`python -m pip check`):** `rc=0` (`No broken requirements found.`).
- **Regression Suite (`python -B -m pytest backend/tests backend/model_training/tests -q`):** `rc=0` — **`43 passed, 1 warning`** (`20` Phase 1 + `23` Phase 0; upstream `StarletteDeprecationWarning` on `httpx` / `starlette.testclient`).

---

## 5. Remaining Open Decisions, Git Status Summary & Phase 3 Confirmation

- **Remaining Open Project Owner Decisions (`OPEN` / `UNRESOLVED`):**
  - **`C3`** — Spatial Domain & Basins (`OPEN`)
  - **`C4`** — Bust Target & Numeric Threshold $\tau$ (`OPEN`)
  - **`C5`** — IMD Data Governance (`OPEN`)
  - **`AUD-013`** — Missing baseline documents (`UNRESOLVED`)
- **Git Status Summary (`git -C "D:\Jalpaiguri Hackathon" status --short` — Non-Empty Working Tree, `35` Entries):**
  - The root Git repository has zero commits (`??` untracked working tree entries; **not clean**). Exact entries (`35`):
    - `.env.example`, `.gitignore`, `"CASTGUARD_HexArk_v2  final 2026.pdf"`
    - `PHASE_0_FINAL_CLOSURE_REPORT.md`, `PHASE_0_FINAL_ISSUE_REGISTER.md`, `PHASE_0_FINAL_REPORT.md`, `PHASE_0_FINAL_SCIENTIFIC_VALIDATION.md`, `PHASE_0_FINAL_SUMMARY.json`, `PHASE_0_FINAL_TEST_REPORT.md`, `PHASE_0_FINAL_VERIFICATION_MATRIX.md`, `PHASE_0_PROJECT_OWNER_DECISION_REGISTER.md`, `PHASE_0_REMEDIATION_CHANGELOG.md`
    - `PHASE_1_CHANGELOG.md`, `PHASE_1_FINAL_SUMMARY.json`, `PHASE_1_IMPLEMENTATION_REPORT.md`, `PHASE_1_PRE_EXECUTION_INVENTORY.md`, `PHASE_1_READINESS_AND_BLOCKER_REPORT.md`, `PHASE_1_TEST_REPORT.md`, `PHASE_1_VERIFICATION_MATRIX.md`
    - `PHASE_2_ARCHITECTURE_REPORT.md`, `PHASE_2_C1_DECISION_IMPLEMENTATION_REPORT.md`, `PHASE_2_C2_DECISION_IMPLEMENTATION_REPORT.md`, `PHASE_2_DEPENDENCY_MATRIX.md`, `PHASE_2_FINAL_SUMMARY.json`, `PHASE_2_FINAL_VERIFICATION_MATRIX.md`, `PHASE_2_IMPLEMENTATION_REPORT.md`, `PHASE_2_MASTER_ROADMAP.md`, `PHASE_2_PHASE3_READINESS_REPORT.md`, `PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md`, `PHASE_2_SCIENTIFIC_CONTRACT.md`
    - `audit/`, `backend/`, `data/`, `docs/`, `requirements.txt`
  - Zero `.env`, `.grib2`, `.nc`, `.idx`, or `backups/` files appear in `git status --short` (protected by `.gitignore`).
- **Explicit Confirmation:** **Phase 3 was NOT started.** Zero datasets were downloaded, zero ingestion/feature/training/calibration/endpoint/DB/UI modules were created, and Phase 1 backend code (`backend/app/`) remains untouched.
