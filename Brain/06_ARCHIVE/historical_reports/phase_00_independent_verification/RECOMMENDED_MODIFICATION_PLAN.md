# Phase 0 Recommended Modification Plan

**Audit Policy:** None of these modifications were applied during this read-only audit. All changes below require authorization and verification before Phase 0 sign-off (`backend_brain.md` remains untouched).

---

## Priority 1 — High-Priority Fixes (Required Before Phase 0 Approval)

### MOD-001 (Fixes `AUD-001`): Reduce Unit Test Temp-Disk Footprint so Default `pytest` Passes on Host
- **Priority:** P1 (High)
- **Files to modify:**
  - [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py) (`generate_matched_samples`)
  - [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py) (`test_matched_samples_are_deterministic_and_trace_to_raw_sources`)
- **Current behavior:** `generate_matched_samples()` unconditionally processes all `3` dates × `4` leads × `4,964` cells (`32.64 MB` CSV), causing `test_phase0_matched_samples.py` to write `~65.3 MB` into `C:\...\Temp` and fail with `Errno 28` when `C:\` has `<65 MB` free.
- **Proposed behavior:** Add optional `issue_dates: tuple[str, ...] | None = None` and `lead_days: tuple[int, ...] | None = None` parameters (defaulting to full `ISSUE_DATES_UTC` and `LEAD_DAYS_CORE` for CLI) so unit tests run determinism + raw traceability on a single date/lead (`1` event = `~2.7 MB` per run) without exhausting `C:\` temp space, AND separately assert SHA-256 / schema integrity on `data/processed/phase0/matched_cases.csv` read-only if present.
- **Tests to add/update:** Update `test_phase0_matched_samples.py` (see `MOD-007` below) and verify default `pytest backend/model_training/tests -v` passes with `exit 0`.
- **Docs to update:** `0.6_matched_sample_generation.md` and `0.7_feasibility_report.md` Section 9.
- **Dependencies:** None.
- **Project Owner approval required?** No (software test-harness fix).

### MOD-002 (Fixes `AUD-002`): Pin Python Dependencies & Initialize Git Repository
- **Priority:** P1 (High)
- **Files to create/modify:**
  - Create `requirements.txt` (or `pyproject.toml`) at workspace root (`D:\Jalpaiguri Hackathon\requirements.txt`)
  - Initialize Git repo (`git init`) after reviewing `.gitignore` (`MOD-008`)
- **Current behavior:** Dependencies exist only in gitignored `.venv/`; `.git` directory does not exist (`git status` fails `rc=128`).
- **Proposed behavior:** Export pinned exact versions (`eccodes==2.50.1`, `cfgrib==0.9.15.1`, `netCDF4==1.7.5.1.post1`, `xarray==2026.9.0`, `numpy==2.4.6`, `pandas==3.1.2`, `scipy==1.17.1`, `pytest==9.2.0`) into `requirements.txt` (with a Windows wheel note explaining `eccodes` without `eccodeslib`), update `.gitignore` (`MOD-008`), run `git init`, and verify `git status` shows zero `.grib2`, `.nc`, `.idx`, `.env`, or `matched_cases.csv` files.
- **Tests / Verification:** Fresh check of `git ls-files --others --exclude-standard` and `pip check`.
- **Docs to update:** `0.3_data_structure_inspection.md` Section 7.
- **Dependencies:** Complete `MOD-008` (`.gitignore` `.env*` & IMD review) BEFORE `git init` / any `git add`.
- **Project Owner approval required?** Confirm repo governance & `matched_events_summary.csv` tracking policy under `C5`.

### MOD-003 (Fixes `AUD-003`): Correct `0.7_feasibility_report.md` Sections 8–9 Audit Record
- **Priority:** P1 (High)
- **Files to modify:** [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) (Sections 8 and 9, lines 106–111)
- **Current behavior:** Claims `"all 4 scripts exit 0"` inside the `0.7` final audit check, when `0.7` only executed `pytest` + artifact existence/section checks.
- **Proposed behavior:** Re-run all `4` scripts safely (`--report-out` / temp output or verified CLI checks) and `pytest` during the post-fix verification gate, and record the **exact commands executed, exit codes, durations, and observed outputs**.
- **Dependencies:** Complete `MOD-001`..`MOD-009` first.
- **Project Owner approval required?** No (factual documentation accuracy).

---

## Priority 2 — Medium-Priority Fixes

### MOD-004 (Fixes `AUD-004`): Update Stale `Next Action` & Dependencies in `backend_brain.md`
- **Priority:** P2 (Medium)
- **Files to modify:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) (lines 31–37)
- **Current behavior:** Rows `0.1`–`0.6` (`DONE`) still read `"Execute 0.2..."` through `"Execute 0.7..."`. Also recommend temporarily setting `0.2` (or `0.6`/`0.7`) status note to reflect remediation until `MOD-001`..`MOD-005` land.
- **Proposed behavior:** Update `Next Action` on `0.1`–`0.6` to `"Completed (evidence verified; see 0.7 for Phase 0 gate)"` (and update `0.2` count to `46` unique files / `252.17 MB`), keeping `0.7` and Phase 0 overall `BLOCKED` until remediation + `C1–C5` Project Owner sign-off.
- **Project Owner approval required?** Only for final transition of `0.7` & Phase 0 to `DONE`.

### MOD-005 (Fixes `AUD-005`): Deduplicate `access_manifest.json` & Clean Untracked `.5b7b6.idx`
- **Priority:** P2 (Medium)
- **Files to modify:**
  - Remove untracked `data/raw/phase0_samples/gefsv12_reforecast/Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx`
  - Deduplicate [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) (remove duplicate `Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` entry; standardize `"dataset"`, `"init_utc"`, `"member"` metadata on all `.idx` rows)
  - Update file counts (`46` unique files: `23` GRIB2 + `22` `.idx` + `1` NetCDF; `252,168,389` bytes) in [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md), [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md), and [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md).
- **Acceptance criteria:** `len(manifest["files"]) == 46` matching exact disk files under `data/raw/phase0_samples/`.
- **Project Owner approval required?** No.

### MOD-006 (Fixes `AUD-006`): Report India-Subgrid Quantization Stats & Add Multi-Issue/Cycle Guards
- **Priority:** P2 (Medium)
- **Files to modify:**
  - [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L131-L151) & line 458
  - [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L85-L185) & lines 290–308
- **Proposed behavior:**
  1. Compute quantization clamp counts and minimum pre-clamp difference specifically over the `4,964` valid Indian mainland cells (in addition to global stats) in `matched_samples_dq_summary.json`, removing stale comment at line 133.
  2. In `read_grib2_step_metadata` / `load_grib2_values_map`, assert all loaded messages in a single bundle share identical `(dataDate, dataTime, perturbationNumber)` and reject duplicate `(startStep, endStep)` with differing grid shapes.
  3. Compute `lead_day` / `lead_hours` cleanly from exact UTC deltas (`req_start_h`, `req_end_h`) and reject non-`00 UTC` issuance if a caller specifically requests `00Z`-indexed daily labels.
- **Tests to add:** Unit tests for mixed `issue_utc`, mixed `perturbationNumber`, and non-`00Z` cycle rejection.
- **Docs to update:** `0.4_time_alignment_check.md` & `0.6_matched_sample_generation.md`.
- **Project Owner approval required?** No.

### MOD-007 (Fixes `AUD-007`): Expand Unit Tests for Scientific Rules & Full Ensemble Traceability
- **Priority:** P2 (Medium)
- **Files to modify:**
  - [test_phase0_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_time_alignment.py)
  - [test_phase0_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_spatial_alignment.py)
  - [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py)
- **Proposed behavior:**
  - Add Lead `9` valid (`[195,219]h`) vs Lead `10` rejected (`MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`), `TRUNCATED_OR_MISSING_FORECAST_STEP`, and `MIXED_SPATIAL_GRID_IN_WINDOW` unit tests.
  - Add spatial coordinate mismatch and inverted-orientation `ValueError` tests.
  - Extend raw GRIB2 verification in `test_phase0_matched_samples.py` to check `fcst_p01_mm`..`fcst_p04_mm`, `fcst_ens_mean_mm`, `fcst_ens_std_mm` (`ddof=1`), `fcst_ens_iqr_mm`, `fcst_error_mean_minus_obs_mm`, and `excluded_cases.csv` assertions.
- **Project Owner approval required?** No.

### MOD-008 (Fixes `AUD-008`): Harden `.gitignore`, Add `.env.example`, and Clarify IMD Summary Scope
- **Priority:** P2 (Medium)
- **Files to modify / create:**
  - [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) (add `.env`, `.env.*`, `!.env.example`)
  - Create `.env.example` with placeholders only (`EARTHDATA_TOKEN=` commented as optional for `C3` IMERG)
  - Update `0.7_feasibility_report.md` Condition `C5` to explicitly decide whether derived summary `matched_events_summary.csv` may be committed or must also be gitignored under IMD terms.
- **Project Owner approval required?** Yes (Condition `C5` decision on derived summaries).

### MOD-009 (Fixes `AUD-009`): Document Sample Non-Independence & Untested Multi-Member Leads `5–9`
- **Priority:** P2 (Medium)
- **Files to modify:** [0.6_matched_sample_generation.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.6_matched_sample_generation.md), [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md), [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md)
- **Proposed behavior:** Explicitly state that `59,568` matched rows span **`3` correlated initialization cycles / `6` IMD calendar dates / `1` July 2019 monsoon episode**, forbid random row-level CV splits in Phase 1, and note that Leads `5–9` (`102–219 h`) were time-verified on `c00` only (`2019070900`), while `5`-member generation was executed across Leads `1–4`.
- **Project Owner approval required?** No (documentation clarity).

---

## Priority 3 — Low-Priority Cleanups

### MOD-010 (Fixes `AUD-010`) & MOD-011 (Fixes `AUD-011`)
- **Priority:** P3 (Low)
- **Files to modify:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) (add `"NO ELEVATED BUST SIGNAL"`, `"Do not recommend evacuation"`, `"Do not declare any area safe"`, chronological evaluation, and abstention rules); copy NOAA public `Description_of_reforecast_data.pdf` or SHA-256 ref into `backend/docs/phase_00_data_feasibility/references/`; remove dead loop in `check_time_alignment.py:389-391`; move `import sys` to top-level in `check_spatial_alignment.py`; add `_FillValue` / `missing_value` fallback in `inspect_phase0_samples.py:69`.
- **Project Owner approval required?** No.

---

## Project Owner Gate (`C1–C5` — Mandatory Before Phase 1)
All `C1–C5` items documented in [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) and [SCIENTIFIC_VALIDATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/SCIENTIFIC_VALIDATION_REPORT.md) require explicit Project Owner approval before Phase 1 may begin.
