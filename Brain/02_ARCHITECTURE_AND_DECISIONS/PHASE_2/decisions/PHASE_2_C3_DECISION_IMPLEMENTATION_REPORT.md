# CASTGUARD — Phase 2 C3 Project Owner Decision Implementation Report

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Date:** `2026-12-02`  
**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Scope:** Recording Project Owner decision **`C3 = Option A` (`APPROVED_BY_PROJECT_OWNER`)** across Phase 2 documentation cleanly while preserving `C1` & `C2`, keeping `C4–C5` and `AUD-013` open, and NOT starting Phase 3.

---

## 1. Approved C3 Decision & Rationale

- **Decision ID:** `C3`
- **Decision Name:** Spatial Domain & Basins
- **Selected Option:** **`OPTION A`**
- **Status:** **`APPROVED_BY_PROJECT_OWNER`**
- **Approved MVP Spatial Contract:**
  - **Geographic Domain:** **Indian mainland**
  - **Spatial Grid:** **`4,964` grid cells**
  - **Spatial Resolution:** **`0.25°`** (`0.25° × 0.25°`)
  - **Initial MVP Scope:** **Indian mainland grid-cell evaluation**
  - **Excluded / Out of Initial MVP Scope:** River basin polygon is not required for Option A baseline; transboundary basin expansion is outside initial MVP scope; **`GPM IMERG` + Earthdata Login integration is NOT selected**.
- **Preserved Prior Decisions:**
  - **`C1` (`APPROVED_BY_PROJECT_OWNER`):** `GEFSv12 Reforecast`, `2000–2019`, `00 UTC`, `5` members (`c00`, `p01..p04`)
  - **`C2` (`APPROVED_BY_PROJECT_OWNER`):** Lead Days `1–9` (`003–219 h`), exact `03:00–03:00 UTC` lossless matching (`10–16`-day `0.50°` hybrid NOT selected)

### Decision Rationale
1. A bounded Indian mainland spatial domain is selected for the initial MVP.
2. The `4,964`-cell, `0.25°` grid provides a defined spatial evaluation scope.
3. A verified basin boundary file is not currently available in the project workspace (`basin_boundary_file_present = false`).
4. The known IMD transboundary headwater masking limitations must remain explicitly documented (`~32.1%–49.9%` masked in identified northern/NE catchment boxes).
5. `C3` approval does not establish spatial completeness, model skill, forecast reliability, or calibration quality.

---

## 2. Preserved Spatial Limitations & Unresolved Provenance Gaps

1. **IMD Transboundary & Coastal Masking (`0.5` Verified):** IMD masks **`32.1%`** (`26–28°N, 88–90°E`: `26/81` cells) to **`49.9%`** (`24–30°N, 88–97°E`: `462/925` cells) of northern/NE catchment boxes (`spatial_alignment_report.json`). Complete transboundary headwater coverage is **NOT** claimed.
2. **Grid Evaluation Scope vs. Hydrological Basins:** Indian mainland grid-cell evaluation (`4,964` cells) does **not** represent complete river-basin coverage (`basin_boundary_file_present = false`). No basin polygon was invented or fabricated.
3. **Multi-Year (`2000–2019`) Cell-Validity Flag:** `4,964` valid cells and exact `0.00000000°` lattice registration are verified strictly on `ind2019_rfp25.nc` (`constant_mask_across_2019 = true`, `129 × 135`, `6.5°N..38.5°N`, `66.5°E..100.0°E`). **`4,964` cells do NOT automatically guarantee valid gauge observations in every grid cell across `2000–2019`**; multi-year `2000–2019` IMD mask invariance and cell-level availability remain flagged for Phase 3 ingestion QA.
4. **Resolution Invariant:** The selected `0.25°` grid resolution is preserved unchanged.

---

## 3. Before / After Decision & Sub-Phase Statuses

| ID | Topic / Scope | Previous Status | Updated Status (`2026-12-02`) | Blocks Phase 3? |
|---|---|---|---|---|
| **`C1`** | Forecast Archive & Ensemble Members (`Option A`) | `APPROVED_BY_PROJECT_OWNER` | **`APPROVED_BY_PROJECT_OWNER`** *(Preserved)* | **NO (Resolved)** |
| **`C2`** | Lead Horizon Cap (`Option A`) | `APPROVED_BY_PROJECT_OWNER` | **`APPROVED_BY_PROJECT_OWNER`** *(Preserved)* | **NO (Resolved)** |
| **`C3`** | Spatial Domain & Basins (`Option A`: Indian mainland, `4,964` cells, `0.25°`) | `OPEN` | **`APPROVED_BY_PROJECT_OWNER`** | **NO (Resolved)** |
| **`C4`** | Bust Target & Numeric Threshold $\tau$ | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`C5`** | IMD Data Governance | `OPEN` | **`OPEN`** *(Unchanged)* | **YES** |
| **`AUD-013`** | Missing External Planning Docs (`CASTGUARD_Revised_Master_Plan_v2.md`, `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`) | `UNRESOLVED` | **`UNRESOLVED`** *(Unchanged)* | **YES** |
| **`2.8`** | Spatial & Temporal Scope (`C2` & `C3` dependencies) | `BLOCKED` | **`DONE`** *(Both `C2` & `C3` approved; limitations & 2000–2019 QA flag preserved)* | **NO** |

---

## 4. Files Created & Modified (`C3`-Dependent Sections Only)

### Created
- [PHASE_2_C3_DECISION_IMPLEMENTATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/decisions/PHASE_2_C3_DECISION_IMPLEMENTATION_REPORT.md) *(this report)*

### Modified
- [PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/decisions/PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md)
- [2.1_mvp_scope_and_requirements.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.1_mvp_scope_and_requirements.md)
- [2.8_spatial_temporal_scope.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.8_spatial_temporal_scope.md)
- [2.9_data_governance_and_provenance.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.9_data_governance_and_provenance.md)
- [2.11_mvp_acceptance_and_phase3_readiness.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.11_mvp_acceptance_and_phase3_readiness.md)
- [PHASE_2_DEPENDENCY_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/dependency_matrices/PHASE_2_DEPENDENCY_MATRIX.md)
- [PHASE_2_SCIENTIFIC_CONTRACT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/PHASE_2_SCIENTIFIC_CONTRACT.md)
- [PHASE_2_PHASE3_READINESS_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/approvals/PHASE_2_PHASE3_READINESS_REPORT.md)
- [PHASE_2_FINAL_VERIFICATION_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/reports/PHASE_2_FINAL_VERIFICATION_MATRIX.md)
- [PHASE_2_FINAL_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_2_FINAL_SUMMARY.json)
- [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

---

## 5. Verification Commands & Observed Results

Executed cleanly using `D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe`:
- **Consistency, Provenance & JSON Validation (`verify_c3_update.py`):**
  - `C1_C2_C3_APPROVED_AND_C4_C5_OPEN_OK open= ['C4', 'C5']` (`C1`, `C2`, and `C3` verified `Option A` + `APPROVED_BY_PROJECT_OWNER`; `2.2` & `2.8` verified `DONE`; `2.1`, `2.9`, `2.11`, and `phase_3_ready` verified `BLOCKED`/`false`).
  - `AUD013_ABSENT_AND_ZERO_SHAPEFILES_VERIFIED` (`CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` confirmed absent; zero `.shp`/`.geojson` basin geometry files fabricated; `GPM IMERG` + Earthdata explicitly excluded in `2.9`).
  - `LINKS_OK checked=229 broken=0` (`0` broken `file:///` Markdown links across `backend_brain.md`, `backend/docs/phase_02_scientific_contract/*.md`, `docs/architecture/*.md`, and `PHASE_2_*.md`).
- **Environment Check (`python -m pip check`):** `rc=0` (`No broken requirements found.`).
- **Regression Suite (`python -B -m pytest backend/tests backend/model_training/tests -q`):** `rc=0` — **`43 passed, 1 warning`** (`20` Phase 1 + `23` Phase 0; upstream `StarletteDeprecationWarning` on `httpx` / `starlette.testclient`).

---

## 6. Remaining Open Decisions, Git Status Summary & Phase 3 Confirmation

- **Remaining Open Project Owner Decisions (`OPEN` / `UNRESOLVED`):**
  - **`C4`** — Bust Target & Numeric Threshold $\tau$ (`OPEN`)
  - **`C5`** — IMD Data Governance (`OPEN`)
  - **`AUD-013`** — Missing baseline documents (`UNRESOLVED`)
- **Git Status Summary (`git -C "D:\Jalpaiguri Hackathon" status --short` — Non-Empty Working Tree, `36` Entries):**
  - The root Git repository has zero commits (`??` untracked working tree entries; **not clean**). Exact entries (`36`):
    - `.env.example`, `.gitignore`, `"CASTGUARD_HexArk_v2  final 2026.pdf"`, `requirements.txt`
    - `PHASE_0_FINAL_CLOSURE_REPORT.md`, `PHASE_0_FINAL_ISSUE_REGISTER.md`, `PHASE_0_FINAL_REPORT.md`, `PHASE_0_FINAL_SCIENTIFIC_VALIDATION.md`, `PHASE_0_FINAL_SUMMARY.json`, `PHASE_0_FINAL_TEST_REPORT.md`, `PHASE_0_FINAL_VERIFICATION_MATRIX.md`, `PHASE_0_PROJECT_OWNER_DECISION_REGISTER.md`, `PHASE_0_REMEDIATION_CHANGELOG.md`
    - `PHASE_1_CHANGELOG.md`, `PHASE_1_FINAL_SUMMARY.json`, `PHASE_1_IMPLEMENTATION_REPORT.md`, `PHASE_1_PRE_EXECUTION_INVENTORY.md`, `PHASE_1_READINESS_AND_BLOCKER_REPORT.md`, `PHASE_1_TEST_REPORT.md`, `PHASE_1_VERIFICATION_MATRIX.md`
    - `PHASE_2_ARCHITECTURE_REPORT.md`, `PHASE_2_C1_DECISION_IMPLEMENTATION_REPORT.md`, `PHASE_2_C2_DECISION_IMPLEMENTATION_REPORT.md`, `PHASE_2_C3_DECISION_IMPLEMENTATION_REPORT.md`, `PHASE_2_DEPENDENCY_MATRIX.md`, `PHASE_2_FINAL_SUMMARY.json`, `PHASE_2_FINAL_VERIFICATION_MATRIX.md`, `PHASE_2_IMPLEMENTATION_REPORT.md`, `PHASE_2_MASTER_ROADMAP.md`, `PHASE_2_PHASE3_READINESS_REPORT.md`, `PHASE_2_PROJECT_OWNER_DECISION_REGISTER.md`, `PHASE_2_SCIENTIFIC_CONTRACT.md`
    - `audit/`, `backend/`, `data/`, `docs/`
  - Zero `.env`, `.grib2`, `.nc`, `.idx`, `.shp`, `.geojson`, or `backups/` files appear in `git status --short`.
- **Explicit Confirmation:** **Phase 3 was NOT started.** Zero datasets downloaded, zero ingestion/spatial/feature/training/calibration/endpoint/DB/UI code created, and Phase 1 backend code (`backend/app/`) remains untouched.
