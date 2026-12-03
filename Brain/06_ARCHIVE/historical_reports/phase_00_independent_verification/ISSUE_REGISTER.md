# Phase 0 Independent Audit — Issue Register

All issues discovered during the independent read-only audit of CASTGUARD Phase 0, grouped strictly by severity.

---

## CRITICAL Issues
*(None identified. Core alignment math, causality boundaries, raw data integrity, and `CONDITIONAL GO` gating hold without leakage or data corruption.)*

---

## HIGH-Priority Issues

### AUD-001 — Default `pytest` Suite Fails on Low-Space System `%TEMP%` (`C:\`)
| Field | Details |
|---|---|
| **Issue ID** | `AUD-001` |
| **Severity** | High |
| **Category** | Testing / Reproducibility |
| **Location** | [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py#L25-L41); [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L154-L485) |
| **Expected behavior** | Running `& ".venv\Scripts\pytest.exe" backend/model_training/tests -v` (as documented in `0.6` and `0.7`) should succeed reliably in the host environment without exhausting system drive temp space. |
| **Actual behavior** | Running `pytest` with default `%TEMP%` on `C:\` (`0.02 GB` free) **FAILED** (`1 failed, 9 passed`, exit code `1`) with `OSError: [Errno 28] No space left on device` at `generate_matched_samples.py:221`/`310` because `test_matched_samples_are_deterministic_and_trace_to_raw_sources` triggers two full `32.64 MB` (`~65.3 MB`) `matched_cases.csv` writes inside `tmp_path` (`C:\`). Redirecting `--basetemp` to `D:\` (`48.44 GB` free) allowed `10 passed in 36.53s`. |
| **Evidence** | Task `task-254` pytest output (`FAILED ... OSError: [Errno 28] No space left on device`); `Get-PSDrive C, D` (`C` FreeGB=`0.02`, `D` FreeGB=`48.44`); Task `task-260` (`--basetemp=D:\_audit_pt_tmp`: `10 passed in 36.53s`). |
| **Impact** | Documented test command fails on the current host machine; repeated test runs silently fill `C:\` temp space and break Phase 0/Phase 1 verification gates. |
| **Required modification** | Add optional spatial/date subsetting parameters (e.g. `issue_dates`, `max_cells` or `sample_bbox`) to `generate_matched_samples()` so the unit test generates deterministic lightweight slices (`<1 MB`) in `tmp_path`, or test determinism on a bounded subset plus hash-verify existing `matched_cases.csv` in read-only mode. |
| **Acceptance criteria** | Default `pytest backend/model_training/tests -v` (without `--basetemp` workaround) exits `0` with `10+ passed` on this host. |
| **Blocks next phase?** | **Yes** |

---

### AUD-002 — Missing Dependency Manifest & Uninitialized Git Repository
| Field | Details |
|---|---|
| **Issue ID** | `AUD-002` |
| **Severity** | High |
| **Category** | Architecture / Reproducibility / Governance |
| **Location** | Workspace root (`D:\Jalpaiguri Hackathon`) — absence of `requirements.txt` / `pyproject.toml` and `.git/` |
| **Expected behavior** | Phase 0 Python dependencies should be recorded in a versioned manifest (`requirements.txt` or `pyproject.toml`), and a Git repository should be initialized so `.gitignore` actively protects restricted IMD raw/derived files. |
| **Actual behavior** | `requirements.txt`, `pyproject.toml`, and `setup.py` do not exist (`exists=False`); dependencies (`eccodes==2.50.1`, `cfgrib==0.9.15.1`, `netCDF4==1.7.5.1.post1`, `xarray==2026.9.0`, etc.) live only inside gitignored `.venv/`. `git status` fails (`exit 128: fatal: not a git repository`). |
| **Evidence** | Stage A inventory check (`requirements.txt: exists=False`, `pyproject.toml: exists=False`, `Has .git dir: False`, `pip list` output). |
| **Impact** | Cannot recreate the exact parser stack (especially Windows-compatible `eccodes==2.50.1` without `eccodeslib`) on another machine; `.gitignore` rules are inert without an initialized Git repo. |
| **Required modification** | Export a clean pinned `requirements.txt` / `pyproject.toml` (recording exact `eccodes==2.50.1` Windows constraint) and run `git init` after verifying `.gitignore` excludes all protected IMD/raw files (`git status --short` audit). |
| **Acceptance criteria** | `requirements.txt` (or `pyproject.toml`) exists and cleanly installs `.venv`; `git status` succeeds and `git ls-files` shows zero `.grib2`, `.nc`, `.idx`, or `matched_cases.csv` files. |
| **Blocks next phase?** | **Yes** |

---

### AUD-003 — Unsubstantiated Script Execution Claim in `0.7_feasibility_report.md`
| Field | Details |
|---|---|
| **Issue ID** | `AUD-003` |
| **Severity** | High |
| **Category** | Documentation / Audit Integrity |
| **Location** | [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md#L106-L110) (Sections 8 & 9) |
| **Expected behavior** | Sub-phase `0.7` Sections 8 and 9 must state the exact commands actually run during the `0.7` audit and their exact observed outputs/timings. |
| **Actual behavior** | Section 9 states `"Recorded in final audit check (10/10 Phase 0 pytest tests passing; all 4 scripts exit 0)"`, even though the `0.7` audit command (`task-200`) ran only `pytest` + a 26-file/13-section existence check — it did **not** invoke `inspect_phase0_samples.py`, `check_time_alignment.py`, or `check_spatial_alignment.py` directly in that run (they had been run earlier in `0.3`–`0.5`). |
| **Evidence** | [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md#L106-L110) vs actual command output in `task-200` (`pytest ... 10 passed in 74.69s`, no CLI execution of the 3 earlier scripts). |
| **Impact** | Violates strict evidence traceability by reporting earlier-phase runs as if they were re-executed during `0.7`. |
| **Required modification** | Update `0.7_feasibility_report.md` Sections 8 & 9 to list the exact commands run in `0.7` (or explicitly run all 4 scripts into a non-destructive audit/temp path and record exact exit codes and timings). |
| **Acceptance criteria** | Every command and result listed in `0.7_feasibility_report.md` Sections 8–9 matches an exact executed command and logged output. |
| **Blocks next phase?** | **Yes** |

---

## MEDIUM-Priority Issues

### AUD-004 — Stale `Next Action` & Dependency Fields in `backend_brain.md`
| Field | Details |
|---|---|
| **Issue ID** | `AUD-004` |
| **Severity** | Medium |
| **Category** | Documentation |
| **Location** | [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L31-L36) |
| **Expected behavior** | Completed rows (`DONE`) in `backend_brain.md` should show `"None (completed)"` or completed handover state in `Next Action`, not outdated instructions to run already-finished sub-phases. |
| **Actual behavior** | Rows `0.1`–`0.6` are marked `DONE` yet retain stale `Next Action` strings (`"Execute 0.2 Data Access Verification"` on `0.1`, `"Execute 0.3..."` on `0.2`, ..., `"Execute 0.7 Feasibility Report & Go/No-Go"` on `0.6`), and row `0.1` still says `"Open decisions carried to 0.7"`. |
| **Evidence** | Direct read of [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L31-L37). |
| **Impact** | Misleads reviewers/agents about which actions remain pending in the live master tracker. |
| **Required modification** | Update `Blockers & Dependencies` and `Next Action` for `0.1`–`0.6` to reflect completed status and point open Phase 0 gate items cleanly to `0.7`. |
| **Acceptance criteria** | Zero completed rows in `backend_brain.md` instruct executing already-completed sub-phases. |
| **Blocks next phase?** | No |

---

### AUD-005 — Duplicate Entry in `access_manifest.json`, Misreported File Count (`47` vs `46`), and Untracked `.5b7b6.idx` File
| Field | Details |
|---|---|
| **Issue ID** | `AUD-005` |
| **Severity** | Medium |
| **Category** | Data / Documentation |
| **Location** | [access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json), [0.2_data_access_verification.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.2_data_access_verification.md#L34-L58), [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md#L27), [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L32), and `data/raw/phase0_samples/gefsv12_reforecast/Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` |
| **Expected behavior** | Manifest should contain unique entries matching the exact files and total bytes on disk, with zero untracked sidecar artifacts in `data/raw/`. |
| **Actual behavior** | `access_manifest.json` has `47` entries for **`46` unique files** (`23` `.grib2` + **`22`** `.idx` + `1` `.nc`) because `Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` (`5,962 B`) appears twice (`entries` 2 and 24), inflating total bytes from `252,168,389 B` to `252,174,351 B`. Subset `.idx` entries also omit `"dataset"`, `"init_utc"`, and `"member"` keys. Additionally, `cfgrib.open_datasets()` left an untracked `8,612 B` file (`Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx`) in `data/raw/`, making `47` files physically present on disk (none matching the claimed `23 .idx` sidecars). |
| **Evidence** | Stage C Python manifest check (`Manifest entry count: 47 Unique local_paths: 46; Duplicates: {'Days_1-10__apcp_sfc_2019070900_c00.grib2.idx': 2}; Unique counts: grib2=23, idx=22, nc=1; Extra untracked files: [...5b7b6.idx]`). |
| **Impact** | Inaccurate inventory count (`23` vs `22` `.idx`, `47` vs `46` unique files, `5,962 B` double-count) propagated into `0.2`, `0.7`, `PHASE_0_FINAL_REPORT.md`, and `backend_brain.md`. |
| **Required modification** | Remove `Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` (or pass `indexpath=''` if ever invoking `cfgrib`), deduplicate `access_manifest.json` (`46` unique files, `252,168,389` bytes, consistent metadata keys), and update counts in `0.2`, `0.7`, `PHASE_0_FINAL_REPORT.md`, and `backend_brain.md`. |
| **Acceptance criteria** | `len(manifest["files"]) == len(unique paths) == len(files on disk under data/raw/phase0_samples) == 46` and documentation matches exact counts and bytes. |
| **Blocks next phase?** | No |

---

### AUD-006 — Global vs India-Subgrid Quantization Count & Missing Multi-Issue/Cycle Guards in Scripts
| Field | Details |
|---|---|
| **Issue ID** | `AUD-006` |
| **Severity** | Medium |
| **Category** | Code / Data |
| **Location** | [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L131-L136); [matched_samples_dq_summary.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/matched_samples_dq_summary.json#L38-L39); [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L85-L185) & [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L290-L308) |
| **Expected behavior** | `matched_samples_dq_summary.json` should report negative quantization clamping specifically inside the target valid Indian mainland cells (in addition to global if desired); `read_grib2_step_metadata` / `load_grib2_values_map` should reject mixed `issue_utc` or mixed `perturbation_number` inputs; `lead_day` should handle non-`00 UTC` cycles cleanly. |
| **Actual behavior** | 1) `generate_matched_samples.py:133` has unfinished comment `# Count negative quantization adjustments inside India subgrid later`, while line 135 accumulates global `raw_diff < 0.0` (`3,210,427` global cell-step events) and `0.6` reports it alongside India-only `matched_cases.csv` metrics. 2) `check_time_alignment.py` uses `full_steps[0].issue_utc` without asserting uniform `issue_utc`/`perturbation_number`, `load_grib2_values_map` keys only by `(s, e)` (allowing silent overwrite across files), and `lead_day = req_end_h // 24` silently yields `0` or off-by-1 values for `06/12/18 UTC` operational GEFSv12 runs. |
| **Evidence** | Direct code read of `generate_matched_samples.py:131-136` and `check_time_alignment.py:182-184, 290-308, 355`. |
| **Impact** | Unfinished comment in production-style script, inflated global clamping metric in DQ summary, and silent failure hazards if reused on multi-cycle operational GEFSv12 (`C1` Option B/C). |
| **Required modification** | Compute and emit `india_valid_quantization_clamped_cell_events` & `india_valid_min_preclamp_diff_mm` in `generate_matched_samples.py`; assert single `issue_utc` and `perturbation_number` per bundle in `check_time_alignment.py`; replace `req_end_h // 24` with explicit calendar-day / exact lead-hour definitions. |
| **Acceptance criteria** | DQ JSON separately reports India-valid vs global quantization stats; unit tests confirm `ValueError` on mixed issue/member GRIB2 inputs and non-00Z handling. |
| **Blocks next phase?** | **Yes** if Phase 1 uses operational multi-cycle `noaa-gefs-pds`; No for `00 UTC` Phase 0 baseline. |

---

### AUD-007 — Missing Unit Tests for Lead `9->10` Cutoff, Error Branches, and Full Ensemble Traceability
| Field | Details |
|---|---|
| **Issue ID** | `AUD-007` |
| **Severity** | Medium |
| **Category** | Testing |
| **Location** | [test_phase0_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_time_alignment.py); [test_phase0_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_spatial_alignment.py); [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py#L63-L97) |
| **Expected behavior** | Unit tests should exercise every critical alignment rule and every computed output column (`Lead 9` valid vs `Lead 10` `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`, `TRUNCATED_OR_MISSING_FORECAST_STEP`, `MIXED_SPATIAL_GRID_IN_WINDOW`, spatial coordinate mismatch errors, and `p01..p04`/ensemble statistics traceability). |
| **Actual behavior** | `test_phase0_time_alignment.py` only tests synthetic `k=0` and `k=1`. `test_phase0_spatial_alignment.py` omits coordinate-error tests. `test_phase0_matched_samples.py` only verifies `fcst_c00_mm` and `obs_imd_mm`, skipping `p01..p04`, `ens_mean`, `ens_std`, `ens_iqr`, `fcst_error_mean_minus_obs_mm`, and `excluded_cases.csv`. |
| **Evidence** | Direct line-by-line review of all 4 test files (`test_phase0_*.py`). |
| **Impact** | Regressions in `Lead 9/10` rejection, perturbed member indexing (`p01..p04`), or ensemble std/IQR formulas would pass the current test suite undetected. |
| **Required modification** | Add unit tests covering Lead 9 valid / Lead 10 `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`, truncated step rejection, mixed grid rejection, spatial alignment error raises, and full-ensemble (`c00..p04` + stats) raw GRIB2 verification. |
| **Acceptance criteria** | All new unit tests pass cleanly without relying solely on manual spot checks. |
| **Blocks next phase?** | **Yes** before Phase 1 feature scaling. |

---

### AUD-008 — Data Governance & Secret-Hygiene Gaps (`.env`, `.env.example`, `matched_events_summary.csv` Scope)
| Field | Details |
|---|---|
| **Issue ID** | `AUD-008` |
| **Severity** | Medium |
| **Category** | Security / Governance |
| **Location** | [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore); workspace root; [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv) |
| **Expected behavior** | `.gitignore` should explicitly ignore `.env` / `*.env` files; `.env.example` should document placeholder environment config if credentials (e.g., Earthdata) may be introduced; and IMD-derived outputs (`matched_events_summary.csv` containing `all_india_cosine_obs_mm` & `obs_max_mm`) should have explicit governance clearance. |
| **Actual behavior** | `.gitignore` does not list `.env` or `*.env` (though no `.env` currently exists); `.env.example` does not exist; `matched_events_summary.csv` is not gitignored and contains derived All-India observed rainfall summaries without explicitly noting whether aggregate summaries are excluded from IMD's raw-data ban. |
| **Evidence** | Direct read of [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) and [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv). |
| **Impact** | Risk of accidental `.env` commit in Phase 1 (e.g., if `C3` approves NASA GPM IMERG Earthdata tokens) and ambiguity over sharing `data/processed/` summaries. |
| **Required modification** | Add `.env` and `*.env` to `.gitignore`, add placeholder-only `.env.example`, and include `matched_events_summary.csv` governance status under Condition `C5`. |
| **Acceptance criteria** | `.gitignore` covers `.env*`, `.env.example` contains placeholders only, and `C5` explicitly covers derived summaries. |
| **Blocks next phase?** | **Yes** before Phase 1 credentialed APIs or external repo publication. |

---

### AUD-009 — Sample Non-Independence & Untested Multi-Member Leads `5–9` Generalization
| Field | Details |
|---|---|
| **Issue ID** | `AUD-009` |
| **Severity** | Medium |
| **Category** | Scientific / Documentation |
| **Location** | [0.6_matched_sample_generation.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.6_matched_sample_generation.md); [PHASE_0_FINAL_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/reports/PHASE_0_FINAL_REPORT.md); [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md); [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py#L228-L425) |
| **Expected behavior** | Reports must explicitly distinguish `59,568` correlated grid-cell rows from the true effective sample size (`3` consecutive forecast cycles / `6` IMD dates / `1` monsoon episode) and disclose that multi-member `c00..p04` matching was executed only for Leads `1–4` (`0–102h` subsets), whereas Leads `5–9` were verified only on `c00` (`2019070900`). Also `excluded_cases.csv` should apply uniform lead coverage (`0..16`) across evaluated files rather than asymmetric ranges. |
| **Actual behavior** | Documents highlight `59,568` matched rows without stating the `6` distinct IMD dates / overlapping-date spatial correlation warning; `0.7` claims Lead `1–9` feasibility globally even though multi-member ensemble generation in `0.6` only ran on Leads `1–4`; and `excluded_cases.csv` logs `k in (0, 5)` for `subset_0_102h`, `k in (5..16)` for `c00`, and `k in (0..4)` for `p05..p10`. |
| **Evidence** | Stage F CSV audit (`3` `issue_time_utc`, `6` `imd_date_label`, `4` `lead_day`, `4,964` spatially correlated IDW cells); `excluded_cases.csv` counts (`3, 3, 5, 7, 12, 6, 6, 18 = 60`). |
| **Impact** | Risk of future engineers misinterpreting `59,568` rows as IID statistical power or assuming Leads `5–9` multi-member files were already processed end-to-end. |
| **Required modification** | Add an explicit effective-sample-size and Lead `5–9` single-member verification caveat in `0.6`, `0.7`, and `PHASE_0_FINAL_REPORT.md`, and optionally include a full-10-day 5-member Phase 1 smoke test for Leads `5–9`. |
| **Acceptance criteria** | Documentation explicitly states `3` issue cycles / `6` verification dates / `1` episode and separates Lead `1–4` (5-member verified) from Lead `5–9` (`c00`-only time verified). |
| **Blocks next phase?** | No (pipeline feasibility still holds). |

---

## LOW-Priority Issues

### AUD-010 — Omission of Fixed Project Boundary Terminology & Scratch-Only External Citations
| Field | Details |
|---|---|
| **Issue ID** | `AUD-010` |
| **Severity** | Low |
| **Category** | Documentation |
| **Location** | [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L10-L15); [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md#L150); [0.7_feasibility_report.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.7_feasibility_report.md) |
| **Expected behavior** | Project guardrails should capture all fixed non-goals (`Recommend evacuation`, `Declare any area safe`), exact `TRUST` wording (`"NO ELEVATED BUST SIGNAL"`), and chronological evaluation / abstention rules; external PDF documentation referenced in `0.1` (`Description_of_reforecast_data.pdf`) should be linked stably or stored inside a repo reference folder rather than external conversation scratch. |
| **Actual behavior** | `backend_brain.md` omits `"NO ELEVATED BUST SIGNAL"`, `"Recommend evacuation"`, `"Declare any area safe"`, and chronological evaluation rules; `0.1` references scratch-directory PDFs outside the project root (`UNVERIFIED` locally from repo alone). |
| **Evidence** | Direct read of [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md#L10-L15) and [0.1_data_source_research.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_0/subphases/0.1_data_source_research.md#L150). |
| **Impact** | Minor loss of self-containment and boundary completeness in project docs. |
| **Required modification** | Add exact boundary wording to `backend_brain.md` and copy the public NOAA `Description_of_reforecast_data.pdf` (or record immutable URLs + hash) into `backend/docs/phase_00_data_feasibility/references/`. |
| **Acceptance criteria** | `backend_brain.md` captures all fixed boundaries; NOAA public specification PDF or hash-verified archive exists in repo docs. |
| **Blocks next phase?** | No |

---

### AUD-011 — Minor Code Quality & Edge-Case Handling Issues
| Field | Details |
|---|---|
| **Issue ID** | `AUD-011` |
| **Severity** | Low |
| **Category** | Code |
| **Location** | [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py#L389-L391); [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py#L203-L205); [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py#L69) |
| **Expected behavior** | Clean top-level imports, no dead loops, and safe handling if NetCDF `RAINFALL` falls back to `missing_value` when `_FillValue` is absent. |
| **Actual behavior** | `check_time_alignment.py:389-391` contains a dead loop (`for ev in full_evaluations: pass`); `check_spatial_alignment.py:203-205` performs mid-function `import sys` and `sys.path.insert`; `inspect_phase0_samples.py:69` reads `_FillValue` without falling back to `missing_value` / `-999.0`. |
| **Evidence** | Direct code read of all three scripts. |
| **Impact** | Minor maintainability smell only. |
| **Required modification** | Remove dead loop, move imports to module top-level, and check `_FillValue` / `missing_value` fallback safely. |
| **Acceptance criteria** | Code clean under linter/review with identical JSON outputs. |
| **Blocks next phase?** | No |

---

## INFORMATIONAL Items

### AUD-012 — Phase 1 Storage & Subsetting Architecture Recommendation
| Field | Details |
|---|---|
| **Issue ID** | `AUD-012` |
| **Severity** | Informational |
| **Category** | Architecture |
| **Location** | [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py); [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py) |
| **Expected behavior** | Multi-year Phase 1 ingestion should avoid writing multi-gigabyte verbose CSVs with repeated source-filename strings per cell. |
| **Actual behavior** | `matched_cases.csv` stores `29` text columns including repeated `source_grib_files` (`~550 B/row`, `32.6 MB` for just `12` events). Scaling to `20 years × 365 days × 9 leads` (~326M rows) in CSV would require `~180 GB`. |
| **Evidence** | Observed `matched_cases.csv` size (`32,637,049` bytes for `59,568` rows). |
| **Impact** | Disk and I/O bottleneck if Phase 1 copies Phase 0's CSV schema directly. |
| **Required modification** | In Phase 1 (after C1–C5 approval), store gridded features/targets in normalized Parquet / Zarr / NetCDF keyed by `event_id`, not repeated CSV metadata strings. |
| **Acceptance criteria** | Phase 1 storage schema design addresses disk scaling prior to multi-year download. |
| **Blocks next phase?** | No |
