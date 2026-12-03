# CASTGUARD — Prioritized Remediation Roadmap

**Audit Date:** `2026-12-02`  
**Policy:** No fixes implemented during this strictly read-only audit. Execute in exact dependency order below **only after Project Owner remediation authorization**.

---

## Priority Tier 1 — Immediate Phase 0 Engineering & Governance Blockers (`Must Complete First`)

1. **`FIX-01` (`AUD-008` + `AUD-002` Prep): Harden `.gitignore` & Create `.env.example` *(Before `git init`)* **
   - **Action:** Add `.env`, `.env.*`, `!.env.example` (and clarify `matched_events_summary.csv` handling per `C5`) to [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore); create placeholder-only `.env.example`.
   - **Dependencies:** None (must precede `FIX-04`).
   - **Acceptance:** Zero secrets tracked; `.gitignore` matches security rules.

2. **`FIX-02` (`AUD-005`): Clean Untracked Sidecar & Deduplicate Manifest**
   - **Action:** Remove untracked `data/raw/phase0_samples/gefsv12_reforecast/Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` (`8,612 B`); deduplicate [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) (`46` unique entries, `252,168,389` true bytes, uniform metadata keys).
   - **Acceptance:** Exact `1:1` match (`46` entries == `46` disk files in `data/raw/phase0_samples/`).

3. **`FIX-03` (`AUD-001`, `AUD-006`, `AUD-007`, `AUD-011`, `AUD-015`, `AUD-016`): Phase 0 Script Hardening & Complete Unit Test Suite**
   - **Action:**
     - Add optional `issue_dates` / `lead_days` params to `generate_matched_samples()` (`generate_matched_samples.py`) so determinism pytest runs on 1 slice (`~2.7 MB`/run) in `%TEMP%` without risking `Errno 28` on `C:\`, plus read-only hash check of existing full `matched_cases.csv`; reuse computed `diff` cleanly instead of double global subtraction (`AUD-016`) and compute `india_valid_quantization_clamped_cell_events` (`9,561` expected) & `india_valid_min_preclamp_diff_mm` (`-0.09 mm`) separately from global (`AUD-006`).
     - In `check_time_alignment.py`, assert uniform `(dataDate, dataTime, perturbationNumber)` & non-overlapping shapes (`AUD-006`), generalize `lead_day` away from `req_end_h // 24` (`AUD-006`), handle missing year-boundary IMD dates via `.get()` + explicit rejection (`AUD-016`), and remove dead loop `line 389-391` (`AUD-011`).
     - In `inspect_phase0_samples.py:69` and `check_spatial_alignment.py:36`, safely fall back from `_FillValue` to `missing_value` (`AUD-011`, `AUD-015`); fix `check_spatial_alignment.py:102, 128` (`len(imd_lats_asc) >= 2`, `gefs_global_2d.shape`, `imd_lons_asc % 360.0` diff) and move `import sys` to top-level (`AUD-011`).
     - Expand `test_phase0_*.py` (`AUD-007`, `AUD-015`) covering Lead `9->10`, truncated/mixed-grid rejections, spatial coordinate errors, CLI execution checks, `p01..p04` + ensemble stats traceability, and year-boundary date rejection.
   - **Regression Verification:** Default `pytest backend/model_training/tests -v` (no `--basetemp`) passes `100%` (`0` skips/failures), plus all `4` CLI scripts run `rc=0` with identical `matched_cases.csv` SHA-256 (`fa86f792...`).

4. **`FIX-04` (`AUD-002`): Pin Dependencies & Initialize Git Repository**
   - **Action:** Export pinned versions (`eccodes==2.50.1`, etc.) to root `requirements.txt` (with Windows `win_amd64` wheel note); verify `pip check` exit `0`; run `git init` after `FIX-01` & `FIX-02`; audit `git status` confirming zero `.grib2`, `.nc`, `.idx`, `.env`, or `matched_cases.csv` appear as untracked/staged.

---

## Priority Tier 2 — Documentation Alignment & Human Project Owner Gates (`Blocks Phase 0 Approval & Phase 1`)

5. **`FIX-05` (`AUD-003`, `AUD-004`, `AUD-005`, `AUD-009`, `AUD-010`, `AUD-014`): Reconcile Phase 0 Docs & `backend_brain.md`**
   - **Action:** Update counts (`46` unique files / `22` `.idx` / `252,168,389` bytes) in `0.2`, `0.7`, `PHASE_0_FINAL_REPORT.md`, and `backend_brain.md`; add `1` episode / `3` cycles / `6` dates non-independence and Lead `5–9` `c00`-only verification caveats in `0.6`, `0.7`, `PHASE_0_FINAL_REPORT.md`; re-run all `4` scripts + `pytest` after `FIX-03` and update `0.7` Sections 8–9 accurately (`AUD-003`); refresh `backend_brain.md` `Next Action` cells, add fixed boundary phrases (`"NO ELEVATED BUST SIGNAL"`, `"Do not recommend evacuation"`, `"Do not declare any area safe"`), and link audit reports (`AUD-004`, `AUD-010`, `AUD-014`); archive public NOAA PDF hash/reference (`0.1`).
   - **Dependencies:** Must execute **after `FIX-01`–`FIX-04`**.

6. **`GATE-01` (`C1–C5` Project Owner Sign-Off + Phase 0 Formal Closure)**
   - **Action:** Document written decisions for `C1` (archive/member count), `C2` (`Lead 1–9` cap), `C3` (India grid vs basin shapefile / IMERG), `C4` (bust error threshold $\tau$), and `C5` (IMD governance + `matched_events_summary.csv` policy); update `0.7` & Phase 0 to `DONE` in `backend_brain.md`.

7. **`GATE-02` (`AUD-013` + Separate Authorization): Restore Authoritative Roadmap & Authorize Phase 1**
   - **Action:** Place approved `CASTGUARD_Revised_Master_Plan_v2.md` and `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md` (with `1.1–1.10` specs, DB choice, API contract) into workspace, then issue explicit separate authorization to start Phase 1.

---

## Priority Tier 3 — Phase 1 Infrastructure & Architecture Prerequisites (`Post-Authorization`)

8. **`ARCH-01` (`AUD-012`): Design Normalized Phase 1 Storage Schema (Parquet/Zarr/NetCDF)** before multi-year GEFSv12 ingestion (avoiding `~180 GB` CSV expansion) and package `backend/` cleanly (`pyproject.toml`) prior to FastAPI/Pydantic/ML development.
