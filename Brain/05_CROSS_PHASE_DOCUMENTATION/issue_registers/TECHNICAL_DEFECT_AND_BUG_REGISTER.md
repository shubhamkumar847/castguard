# CASTGUARD — Technical Defect and Bug Register

**Audit Date:** `2026-12-02`  
**Total Confirmed Issues:** **`16`** (`0` CRITICAL, **`4` HIGH**, **`7` MEDIUM**, **`4` LOW**, **`1` INFORMATIONAL**)  
**Status Since Prior Phase 0 Audit (`AUD-001`–`AUD-012`):** **`0 / 12` Resolved (`12 / 12` Unresolved)** | **Newly Discovered Issues:** **`4` (`AUD-013`–`AUD-016`)**

---

## 1. Prior Issue Re-Verification Matrix (`AUD-001`–`AUD-012`)

| ID | Prior Audit Status | Modified Since? | Still Exists? | Current Re-Verification Status | Observed Current Evidence |
|---|---|---|---|---|---|
| `AUD-001` | Open (HIGH, Blocker) | **No** | **Yes** | **UNRESOLVED** | `test_phase0_matched_samples.py:25-45` & `generate_matched_samples.py:154-485` unchanged; still generates `~65.3 MB` in `tmp_path` (`pytest` passed today only because `C:\` has `9.54 GB` free vs `0.02 GB` during prior audit). |
| `AUD-002` | Open (HIGH, Blocker) | **No** | **Yes** | **UNRESOLVED** | `requirements.txt`, `pyproject.toml`, `setup.py` still missing; `git -C "D:\Jalpaiguri Hackathon" status` still exits `128`. |
| `AUD-003` | Open (HIGH, Blocker) | **No** | **Yes** | **UNRESOLVED** | `0.7_feasibility_report.md:106-111` untouched; still states `"all 4 scripts exit 0"` inside Section 9 audit step. |
| `AUD-004` | Open (MEDIUM) | **No** | **Yes** | **UNRESOLVED** | `backend_brain.md:31-37` untouched; still contains stale `"Execute 0.2..."`–`"Execute 0.7..."` actions and `47 verified files`. |
| `AUD-005` | Open (MEDIUM) | **No** | **Yes** | **UNRESOLVED** | `access_manifest.json` still has `47` entries for `46` unique files (`Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` duplicated), untracked `8,612 B` `.5b7b6.idx` still exists on disk, and `0.2`/`0.7`/`PHASE_0_FINAL_REPORT.md` counts remain `47` / `23 .idx`. |
| `AUD-006` | Open (MEDIUM, Cond. Blocker) | **No** | **Yes** | **UNRESOLVED** | `generate_matched_samples.py:133` retains unfinished comment & logs global `3,210,427` clamps (audit measured actual Indian-valid count = **`9,561`**, worst = **`-0.090000 mm`**); `check_time_alignment.py` lacks uniform `issue_utc`/`pert` assertions and relies on `req_end_h // 24`. |
| `AUD-007` | Open (MEDIUM, Cond. Blocker) | **No** | **Yes** | **UNRESOLVED** | All 4 test files unchanged; Lead `9->10` cutoff, error paths, `p01..p04` raw assertions, ensemble stats assertions, and `excluded_cases.csv` assertions still absent from pytest. |
| `AUD-008` | Open (MEDIUM, Cond. Blocker) | **No** | **Yes** | **UNRESOLVED** | `.gitignore` unchanged (no `.env*` rules; `matched_events_summary.csv` not ignored); `.env.example` still does not exist. |
| `AUD-009` | Open (MEDIUM) | **No** | **Yes** | **UNRESOLVED** | `0.6`, `0.7`, `PHASE_0_FINAL_REPORT.md` untouched; sample non-independence (`1` episode / `3` cycles / `6` dates) & untested multi-member Leads `5–9` caveat still missing; `excluded_cases.csv` still asymmetric. |
| `AUD-010` | Open (LOW) | **No** | **Yes** | **UNRESOLVED** | `backend_brain.md:10-15` still omits `"NO ELEVATED BUST SIGNAL"`, `"Recommend evacuation"`, `"Declare any location safe"`, chronological evaluation, and `ABSTAIN`; `0.1:150` still cites scratch PDFs. |
| `AUD-011` | Open (LOW) | **No** | **Yes** | **UNRESOLVED** | Dead loop `check_time_alignment.py:389-391`, mid-function `import sys` `check_spatial_alignment.py:203-205`, and unguarded `_FillValue` `inspect_phase0_samples.py:69` untouched. |
| `AUD-012` | Open (INFO) | **No** | **Yes** | **OPEN GUIDANCE** | CSV schema scaling (`32.64 MB` / `12` events -> `~180 GB` multi-year) applies once Phase 1 data design is authorized. |

---

## 2. Full Defect & Issue Specifications (`AUD-001`–`AUD-016`)

### HIGH Severity (`4` Issues — All Unconditional Phase 1 Blockers)

- **`AUD-001` | Code/QA | Phase 0.6** — [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py#L25-L45), [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L154-L485)  
  - **Defect:** Determinism test runs `generate_matched_samples()` twice on full `12` events, writing `~65.3 MB` into default `%TEMP%`, causing `OSError [Errno 28]` on low-space host `C:\` (`0.02 GB` free at Phase 0 audit).  
  - **Required Fix & Acceptance:** Add optional `issue_dates` / `lead_days` filtering to `generate_matched_samples()` so unit tests run determinism on 1 event (`~2.7 MB`/run) + verify existing `matched_cases.csv` read-only if present; default `pytest` exits `0` under `<100 MB` free `%TEMP%`.

- **`AUD-002` | Env/Governance | Phase 0.3 / Phase 1 Gate** — Root (`D:\Jalpaiguri Hackathon`)  
  - **Defect:** Absent `requirements.txt`/`pyproject.toml` and uninitialized Git repo (`git status` exits `128`). `.gitignore` rules do not enforce protection against accidental commits.  
  - **Required Fix & Acceptance:** Pin exact packages (`eccodes==2.50.1`, etc.) in `requirements.txt` / `pyproject.toml`, verify `pip check`, harden `.gitignore` (`AUD-008`), run `git init`, and verify `git status` shows zero `.grib2`, `.nc`, `.idx`, `.env`, or `matched_cases.csv`.

- **`AUD-003` | Documentation/Audit Traceability | Phase 0.7** — [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md#L106-L111)  
  - **Defect:** Sections 8–9 report `"all 4 scripts exit 0"` inside the `0.7` final audit check, when `0.7` originally only executed `pytest` + artifact check.  
  - **Required Fix & Acceptance:** Update Sections 8–9 after remediation to cite the exact verified commands, temp isolation paths, exit codes, and durations executed during `0.7` sign-off.

- **`AUD-013` *(NEW)* | Architecture/Governance | Phase 1 Gate** — Missing `CASTGUARD_Revised_Master_Plan_v2.md` & `CASTGUARD_Final_Backend_Phase_Subphase_Roadmap_v1.md`  
  - **Defect:** The authoritative project master plan and Phase 1–N Backend Execution Roadmap referenced by Phase 1 execution instructions do not exist anywhere in `D:\Jalpaiguri Hackathon`.  
  - **Impact:** Sub-phases `1.1–1.10` definitions (names, dependencies, inputs/outputs), approved DB technology, and CASTGUARD API contracts cannot be retrieved locally; Phase 1 verified completion % is `NOT CALCULABLE` (`Section 13`), and Phase 1 cannot start without inventing specs (forbidden by Sections 5–6).  
  - **Required Fix & Acceptance:** Restore/commit the authoritative roadmap & API contract documents into project docs before authorizing Phase 1.

---

### MEDIUM Severity (`7` Issues)

- **`AUD-004` | Documentation | Phase 0.1–0.7** — [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L31-L37): Stale `Next Action` values on completed rows `0.1–0.6`. (*Non-blocking.*)
- **`AUD-005` | Data/Documentation | Phase 0.2** — [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json), [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md), `Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx`: Duplicate manifest entry (`47` entries vs `46` unique files, `252,168,389 B` vs `252,174,351 B`), untracked `.5b7b6.idx` (`8,612 B`) on disk, missing metadata keys on subset `.idx` rows, and incorrect `47`/`23 .idx` count across `0.2`/`0.7`/`PHASE_0_FINAL_REPORT.md`/`backend_brain.md`. (*Fix before `0.2` verified complete.*)
- **`AUD-006` | Code/Scientific | Phase 0.4 & 0.6** — [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L131-L136), [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L85-L185): Unfinished comment & global quantization clamping metric (`3,210,427`) instead of India-valid count (`9,561`, worst `-0.090000 mm`); missing uniform `issue_utc`/`perturbationNumber`/duplicate `(s,e)` validation across multi-message inputs; `req_end_h // 24` breaks for `06/12/18Z` operational GEFS cycles. (*Conditionally blocks Phase 1 if `C1` uses `noaa-gefs-pds`.*)
- **`AUD-007` | QA/Testing | Phase 0.4–0.6** — [test_phase0_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_time_alignment.py), [test_phase0_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_spatial_alignment.py), [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py): Missing tests for Lead `9->10` cutoff, `TRUNCATED_OR_MISSING_FORECAST_STEP`, `MIXED_SPATIAL_GRID_IN_WINDOW`, spatial coordinate error raises, real IMD mask invariance, `p01..p04` raw traceability, ensemble stats (`std` `ddof=1`, `iqr`), and `excluded_cases.csv`. (*Blocks Phase 1 feature pipeline.*)
- **`AUD-008` | Security/Governance | Phase 0.7** — [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore), [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv): Missing `.env`/`.env.*` ignore rules and `.env.example`; IMD derived-summary clearance (`matched_events_summary.csv`) needs explicit `C5` ruling before Git repo push. (*Blocks credentialed APIs / public repo push.*)
- **`AUD-009` | Scientific/Doc | Phase 0.6 & 0.7** — `0.6`, `0.7`, `PHASE_0_FINAL_REPORT.md`, `generate_matched_samples.py`: Failing to foreground `1` July 2019 monsoon episode / `3` overlapping `00Z` cycles / `6` IMD dates behind `59,568` grid rows; multi-member (`c00..p04`) matching stopped at `102h` (`Leads 1–4`), leaving `Leads 5–9` single-member verified only; asymmetric `excluded_cases.csv` lead windows (`0,5` vs `5..16` vs `0..4`).
- **`AUD-014` *(NEW)* | Governance/Doc Consistency | Cross-Phase** — [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) & [CASTGUARD_HexArk_v2  final 2026.pdf](file:///D:/Jalpaiguri%20Hackathon/CASTGUARD_HexArk_v2%20%20final%202026.pdf): `backend_brain.md` omits references to `audit/phase_00_independent_verification/` and `PHASE_1_*` gate reports, leaving active Phase 0 blockers untracked inside the master index; pitch deck still states 31-member GEFSv12, river-basin flood warning (no basin polygon exists), and full FastAPI/React/ML stack (`0` implemented).

---

### LOW Severity (`4` Issues)

- **`AUD-010` | Documentation | Phase 0.1 & Brain** — [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L10-L15), [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md#L150): Missing exact fixed wording (`"NO ELEVATED BUST SIGNAL"`, `"Recommend evacuation"`, `"Declare any location safe"`, chronological evaluation, `ABSTAIN`) and scratch-only external PDFs.
- **`AUD-011` | Code Quality | Phase 0.3–0.5** — Dead loop [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L389-L391); mid-function `import sys` [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py#L203-L205); missing `missing_value` fallback when `_FillValue` absent in [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py#L69).
- **`AUD-015` *(NEW)* | Code Bug/QA | Phase 0.4 & 0.5** — [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py#L36) & `extract_aligned_india_subgrid` (`lines 100-128`): Line `36` repeats the same unguarded `_FillValue` read without `missing_value` fallback (`line 226` blindly uses `.data`); `line 102` omits `< 2` length guard on `imd_lats_asc` and `gefs_global_2d.shape` verification; `line 128` compares `gefs_lons_asc[lon_idx_arr] - imd_lons_asc` without `% 360.0` wrapping used on `line 116`; and CLI entry points `run_time_alignment_check` / `run_spatial_alignment_check` have zero automated CLI tests.  
  - **Reproduction:** Pass `imd_lons_asc = np.array([-10.0, 0.0])` (or a NetCDF without `_FillValue`, using `missing_value` instead, or a 1-element `imd_lats_asc`) to `extract_aligned_india_subgrid` / `load_imd_grid_and_mask`.  
  - **Required Fix & Tests:** Normalize `imd_lons_asc % 360.0` before error diff, validate array shapes/lengths cleanly, fall back safely to `missing_value`, and add negative/CLI pytest tests.
- **`AUD-016` *(NEW)* | Code Robustness | Phase 0.4 & 0.6** — [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L360-L372), [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L131-L136):  
  1. Unguarded `imd_by_date[target_date]` / `windows_by_date[...]` dict lookups raise unhandled `KeyError` if any late-December initialization window rolls into Jan 1 of the next year when using single-year IMD NetCDF files (`2019`).  
  2. `_reconstruct_member_24h_field` (`generate_matched_samples.py:132`) recomputes `vals_map[seg.source_steps[0]] - vals_map[seg.source_steps[1]]` across full `721×1440` grids even though `compute_segment_field` (`check_time_alignment.py:280`) already computed that exact array and threw it away.  
  - **Required Fix & Tests:** Use `.get()` returning structured `MISSING_IMD_VERIFICATION_DATE` exclusions on boundary rollover, and optionally return pre-clamp diff metrics cleanly without duplicate full-grid subtraction.

---

### INFORMATIONAL (`1` Item)

- **`AUD-012` | Architecture | Phase 0.6 -> Phase 1** — [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py): Replace verbose per-cell CSV strings (`~550 B/row`; `~180 GB` projected for multi-year Phase 1) with Parquet/Zarr/NetCDF normalized on `event_id`.
