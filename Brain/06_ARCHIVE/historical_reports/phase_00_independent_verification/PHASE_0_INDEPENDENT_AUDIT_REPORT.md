# CASTGUARD — Phase 0 Independent Audit Report

**Audit Date:** 2026-12-02  
**Audit Role:** Independent Senior Software, Scientific Data, ML Pipeline & Documentation Auditor  
**Workspace Inspected:** `D:\Jalpaiguri Hackathon`  
**Audit Mode:** Strictly Read-Only against existing project artifacts (`audit/phase_00_independent_verification/` contains new audit deliverables only; zero original files modified)  

---

## 1. Executive Summary & Overall Verdict

**Overall Audit Verdict:** **`VERIFIED WITH LIMITATIONS & NON-CRITICAL CORRECTIONS REQUIRED (NO-PROCEED TO PHASE 1)`**

The core scientific and data-engineering foundation built in Phase 0 is **substantively sound**:
- Real, non-synthetic NOAA **GEFSv12 Reforecast** (`apcp_sfc`, 2019-07-08..10 `00 UTC`) GRIB2 files and **IMD `0.25° × 0.25°`** (`ind2019_rfp25.nc`, `NETCDF3_CLASSIC`) daily gridded rainfall files exist on disk, match their SHA-256 digests (`0` corrupt GRIB2 messages, `0` NetCDF NaNs), and align cleanly on a common `0.25°` Indian mainland lattice (`4,964` cells) with bit-for-bit coordinate equality after latitude reversal.
- The `03:00–03:00 UTC` temporal matching rule (`[24(k-1)+3, 24k+3]h`) and `-0.10 mm` GRIB2 quantization clamping (validated globally across all `23` GRIB2 files: worst difference `-0.100000 mm`) are independently verified for **Lead Days 1–9 (`003–219 h`)**, while Lead `0` (`NON_CAUSAL_PRE_ISSUE_WINDOW`) and Leads `10–16` (`MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`) are correctly rejected.
- All four Phase 0 scripts executed cleanly (`rc=0`) in an isolated temporary directory and reproduced **byte-for-byte identical SHA-256 checksums** for `matched_cases.csv` (`59,568` rows, `fa86f792...`), `matched_events_summary.csv` (`12` events, `62f97759...`), and `excluded_cases.csv` (`60` log entries, `ea6da9a9...`).

However, the independent audit uncovered **12 concrete defects/gaps** (`0` Critical, `3` High, `6` Medium, `2` Low, `1` Informational) that prevent immediate unconditional approval of Phase 0 documentation/test hygiene and reinforce that **`PHASE_1_AUTHORIZATION = NOT AUTHORIZED`**:
1. **Default `pytest` failure on host `%TEMP%` (`AUD-001`, HIGH):** Running `pytest` without redirecting `--basetemp` failed (`1 failed, 9 passed`) with `OSError: [Errno 28] No space left on device` on `C:\` (`0.02 GB` free) because `test_matched_samples_are_deterministic_and_trace_to_raw_sources` writes `~65.3 MB` of full-grid CSVs into default `%TEMP%`. Re-running with `--basetemp` on `D:\` (`48.44 GB` free) passed `10/10` in `36.53s`.
2. **Missing Dependency Manifest & Uninitialized Git Repo (`AUD-002`, HIGH):** No `requirements.txt` / `pyproject.toml` / lockfile exists outside `.venv/`, and `.git` has not been initialized (`git status` exits `128`), leaving `.gitignore` governance un-enforced by version control.
3. **Unverified Execution Claim in `0.7_feasibility_report.md` (`AUD-003`, HIGH):** Section 9 claimed `"all 4 scripts exit 0"` during the `0.7` final audit step, whereas the `0.7` audit command actually executed only `pytest` + a 26-file/section check (the 4 scripts had exited `0` in earlier steps `0.3`–`0.6`, and were re-verified by this audit in a temp directory).
4. **Manifest Duplicate, Untracked `cfgrib` Sidecar, and Stale `backend_brain.md` Actions (`AUD-004`–`AUD-009`, MEDIUM):** `access_manifest.json` double-counts `Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` (`46` unique files, `22` `.idx`, `252,168,389` true bytes vs reported `47` / `23 .idx` / `252,174,351` bytes); an untracked `.5b7b6.idx` file (`8,612` bytes) sits in `data/raw/`; `backend_brain.md` rows `0.1`–`0.6` retain stale `Next Action` values; `generate_matched_samples.py` reports global rather than India-subgrid quantization clamping counts; `check_time_alignment.py` lacks multi-issue/cycle guards; test coverage omits Lead `9/10` boundary and `p01..p04` checks; `.env` is absent from `.gitignore`; and sample non-independence (`3` cycles / `1` monsoon episode) + untested multi-member Leads `5–9` require explicit documentation tightening.

---

## 2. Audit Scope & Workspace Inventory Summary

- **Inspected:** All `74` non-venv files on disk (`1` proposal PDF, `9` markdown docs, `4` scripts, `4` test suites, `6` report JSON/CSV files, `2` processed CSV files, `.gitignore`, and `47` raw files including `1` untracked `cfgrib` `.5b7b6.idx`).
- **Expected 26 Deliverables Count Check:** All `26` reported deliverables exist and are non-empty, **plus** `46` raw sample/index files in `manifest` (`47` entries due to 1 duplicate), `1` untracked `.5b7b6.idx` sidecar, and `CASTGUARD_HexArk_v2  final 2026.pdf` = `74` non-venv files total.
- Detailed file-by-file inventory table is in `SUBPHASE_VERIFICATION_MATRIX.md` and `TEST_AND_REPRODUCIBILITY_REPORT.md` / `SCIENTIFIC_VALIDATION_REPORT.md`.

### Complete Stage A File Inventory Summary

| Artifact Group | Expected Path Pattern | Count on Disk | Size Range / Total | Git Tracked? | Audit Result |
|---|---|---|---|---|---|
| Root Proposal PDF | `CASTGUARD_HexArk_v2  final 2026.pdf` | 1 | `507,350 B` | No (not a Git repo) | Present |
| Root Config / Docs | `.gitignore`, `PHASE_0_FINAL_REPORT.md` | 2 | `257 B` + `6,648 B` | No (not a Git repo) | `.gitignore` lacks `.env`; `PHASE_0_FINAL_REPORT.md` echoes manifest count `47` |
| Backend Brain | `backend/backend_brain.md` | 1 | `6,074 B` | No (not a Git repo) | Stale `Next Action` cells on `0.1`–`0.6` (`AUD-004`) |
| Sub-phase Docs | `backend/docs/phase_00_data_feasibility/0.1..0.7*.md` | 7 | `8,031 B`–`23,329 B` | No (not a Git repo) | All have sections `1..13`; `0` broken links; `0.2` & `0.7` contain factual/audit discrepancies (`AUD-003`, `AUD-005`) |
| Pipeline Scripts | `backend/model_training/scripts/*.py` | 4 | `14,385 B`–`21,767 B` | No (not a Git repo) | All 4 run `rc=0` in temp dir; minor bugs/guards noted (`AUD-006`, `AUD-011`) |
| Unit / Traceability Tests | `backend/model_training/tests/test_phase0_*.py` | 4 | `1,676 B`–`4,292 B` | No (not a Git repo) | Fails in low-space `C:\` `%TEMP%` (`AUD-001`); passes `10/10` with `--basetemp` on `D:\`; coverage gaps (`AUD-007`) |
| Phase 0 Reports | `data/reports/phase0/*` | 6 | `1,831 B`–`50,863 B` | No (not a Git repo) | `access_manifest.json` has 1 duplicate entry (`AUD-005`); `dq_summary` logs global clamp count (`AUD-006`) |
| Processed Outputs | `data/processed/phase0/*.csv` | 2 | `2,242 B` + `32,637,049 B` | No (not a Git repo; `matched_cases.csv` gitignored) | Exact SHA-256 deterministic match (`fa86f792...`, `62f97759...`) |
| Raw GEFSv12 & IMD | `data/raw/phase0_samples/**` | 47 on disk | `252,177,001 B` (incl. `.5b7b6.idx`) | No (gitignored) | `46` manifest-verified unique files (`252,168,389 B`) + `1` untracked `8,612 B` `.5b7b6.idx` |
| Dependency Manifest | `requirements.txt` / `pyproject.toml` | **0** | Missing | N/A | **MISSING** (`AUD-002`) |

---

## 3. What Is Verified vs Not Verified

### Verified Directly from Local Artifacts & Execution
- Existence, size, SHA-256 integrity, and `eccodes`/`netCDF4` readability of `23` GEFSv12 GRIB2 files (`2019070800`, `2019070900`, `2019071000`), `22` unique `.idx` files, and `ind2019_rfp25.nc`.
- `Days:1-10` (`0.25°`, `721×1440`, `00 UTC`, overlapping 3-h/6-h `tp` in `kg m^-2`) vs `Days:10-16` (`0.50°`, `361×720`, 6-hourly `240–384h`), plus Wednesday `p05..p10` presence (`2019071000`, `0–30h`).
- `03:00–03:00 UTC` causal partition for Leads `1–9`, Lead `0` non-causal rejection, Leads `10–16` boundary rejection, `<= -0.100000 mm` quantization diffs across all `23` GRIB2 files, and `00Z vs 03Z` shift error (`MAE=1.325935 mm`, `max=86.150000 mm`).
- Bit-for-bit `0.25°` spatial coordinate alignment (`4,964` Indian mainland cells, `12,451` masked `-999.0` cells).
- Byte-for-byte determinism (`matched_cases.csv`, `matched_events_summary.csv`, `excluded_cases.csv`) and `59,568` unique rows with valid ensemble math and `0` NaNs/negatives.

### Not Verified from Local Repository Artifacts Alone (`UNVERIFIED`)
1. Multi-year **2000–2019** completeness across all dates/members of GEFSv12 Reforecast (only `3` days in July 2019 exist locally).
2. Full **Wednesday `Days:10-35` (`p00..p10`)** files and non-`apcp_sfc` variables (`pwat_eatm`, `cape_sfc`, pressure levels) — not downloaded locally.
3. Live availability/schema of **IMD `1901–2018` / `2020–2025`** NetCDF files and **operational `noaa-gefs-pds` (31-member)** files — external documentation/HTTP probes (`Description_of_reforecast_data.pdf`, `ref_paper_MAUSAM.pdf`, IMD `2024`/`2025`, `noaa-gefs-pds`) were not persisted inside the repo (`0.1` scratch only).
4. **Multi-member Lead Days `5–9`** (`102–219 h`) in `matched_cases.csv` — `p01..p04` slices stop at `102h`, so Leads `5–9` were tested only on single member `2019070900 c00` (`check_time_alignment.py`), never on the full 5-member ensemble.

---

## 4. Issue Count Summary

| Severity | Count | Issue IDs | Blocks Phase 1? |
|---|---:|---|---|
| **CRITICAL** | 0 | — | — |
| **HIGH** | 3 | `AUD-001`, `AUD-002`, `AUD-003` | Yes (3) |
| **MEDIUM** | 6 | `AUD-004`, `AUD-005`, `AUD-006`, `AUD-007`, `AUD-008`, `AUD-009` | Conditional / 3 block scaled Phase 1 (`AUD-006`, `AUD-007`, `AUD-008`) |
| **LOW** | 2 | `AUD-010`, `AUD-011` | No |
| **INFORMATIONAL** | 1 | `AUD-012` | No |
| **Total** | **12** | `AUD-001`..`AUD-012` | — |

---

## 5. Scientific Readiness & Phase 0 Approval Readiness

- **Scientific Feasibility:** **YES (for mainland-India `0.25°` grid-cell historical replay at Lead Days 1–9)**, strictly as an uncalibrated data feasibility baseline — zero forecast skill or `P(BUST)` calibration is demonstrated or claimed, and `3` July 2019 dates (`12` overlapping events) are **wholly insufficient for model training or statistical skill estimation**.
- **Phase 0 Approval Readiness:** **NOT READY WITHOUT CORRECTIONS + HUMAN SIGN-OFF.**
  - Engineering fixes (`AUD-001`..`AUD-008`) must be applied and re-verified cleanly on default host `pytest` and Git/manifest hygiene.
  - Project Owner must explicitly decide unresolved Conditions **`C1–C5`** (`archive/member count`, `Lead 1–9 cap`, `spatial domain / basin shapefile / transboundary IMERG`, `approved bust threshold tau`, `IMD governance`).
- **Phase 1 Authorization:** **`PHASE_1_AUTHORIZATION = NOT AUTHORIZED`**

---

## 6. Recommended Next Action

1. Authorize a targeted Phase 0 remediation pass following [RECOMMENDED_MODIFICATION_PLAN.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/RECOMMENDED_MODIFICATION_PLAN.md) (`AUD-001` through `AUD-011`).
2. Simultaneously obtain explicit written Project Owner decisions on Conditions **`C1–C5`** in [SCIENTIFIC_VALIDATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/06_ARCHIVE/historical_reports/phase_00_independent_verification/SCIENTIFIC_VALIDATION_REPORT.md).
3. Re-run `pytest` cleanly without manual `--basetemp` workarounds and re-verify `backend_brain.md` before transitioning Phase 0 to `DONE` and authorizing Phase 1.
