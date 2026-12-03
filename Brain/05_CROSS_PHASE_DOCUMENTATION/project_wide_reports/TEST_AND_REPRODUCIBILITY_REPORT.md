# CASTGUARD — Test and Reproducibility Report

**Audit Date:** `2026-12-02`  
**Python Environment:** `D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe` (`Python 3.11.9`, `pytest==9.2.0`)  
**Host Storage At Audit Time:** `C:\` `9.54 GB` free (`228.26 GB` total) | `D:\` `48.44 GB` free (`246.45 GB` total)

---

## 1. Automated Test Executions Observed in This Audit Session

| Check | Exact Command | Exit Code | Outcome | Timing / Notes |
|---|---|---:|---|---|
| **Python Dep Integrity** | `.venv\Scripts\python.exe -m pip check` | `0` | **PASS** | `No broken requirements found.` (`24` installed packages verified) |
| **AST Syntax & Marker Sweep** | Python `ast.parse()` across all `8` `.py` files under `backend/` | `0` | **PASS** | `0` syntax errors; `0` `TODO`/`FIXME` comments (`1` unaddressed regular comment at `generate_matched_samples.py:133`) |
| **Pytest (Default `%TEMP%`)** | `.venv\Scripts\python.exe -B -m pytest backend\model_training\tests -v` | `0` | **10 passed, 0 failed, 0 skipped** | Elapsed `67.43s`. *(Note: passed only because `C:\` free space was `9.54 GB`; underlying `AUD-001` `~65.3 MB` temp footprint bug still unpatched)* |
| **Pytest (Isolated Scratch `--basetemp`)** | `.venv\Scripts\python.exe -B -m pytest backend\model_training\tests -v --basetemp=<SCRATCH>\pt_basetemp -o cache_dir=<SCRATCH>\pt_cache` | `0` | **10 passed, 0 failed, 0 skipped** | Elapsed `33.92s`. Clean exit, zero project artifacts mutated |

### Case-by-Case Breakdown (`10 / 10` Existing Unit Tests)
1. `test_phase0_inspection.py::test_inspect_rejects_missing_file` — **PASSED**
2. `test_phase0_inspection.py::test_inspect_rejects_unsupported_signature` — **PASSED**
3. `test_phase0_inspection.py::test_inspect_rejects_missing_vars_netcdf` — **PASSED**
4. `test_phase0_inspection.py::test_inspect_rejects_corrupt_netcdf` — **PASSED**
5. `test_phase0_inspection.py::test_cli_exits_nonzero_on_missing_raw_dir` — **PASSED**
6. `test_phase0_matched_samples.py::test_matched_samples_are_deterministic_and_trace_to_raw_sources` — **PASSED** *(writes `~65.3 MB` twice; omits `p01..p04` & `excluded_cases.csv` assertions — `AUD-001`, `AUD-007`)*
7. `test_phase0_spatial_alignment.py::test_extract_aligned_india_subgrid_flips_latitude_orientation` — **PASSED**
8. `test_phase0_spatial_alignment.py::test_cosine_weighted_mean_respects_mask_and_latitude` — **PASSED**
9. `test_phase0_time_alignment.py::test_exact_lead1_match_and_noncausal_rejection` — **PASSED**
10. `test_phase0_time_alignment.py::test_quantization_clamp_and_excessive_negative_rejection` — **PASSED**

---

## 2. Isolated End-to-End Script Reproducibility Verification

All `4` Phase 0 scripts were executed directly into an isolated scratch output directory (`<appDataDir>\...\scratch\audit_repro`, subsequently cleaned up) without altering any workspace dataset or report:

| Script | Exit Code | Reproduced Output Verification vs Existing Repo Artifacts |
|---|---:|---|
| [inspect_phase0_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/inspect_phase0_samples.py) | **`0`** | Output JSON matches `data/reports/phase0/structure_inspection_summary.json` semantically (`generated_utc` excluded): **`True`** (`23` GRIB2 files, `0` corrupt messages) |
| [check_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_time_alignment.py) | **`0`** | Output JSON matches `data/reports/phase0/time_alignment_report.json` semantically: **`True`** (`9` valid / `8` rejected full run; `MAE=1.325935 mm` sensitivity) |
| [check_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/check_spatial_alignment.py) | **`0`** | Output JSON matches `data/reports/phase0/spatial_alignment_report.json` semantically: **`True`** (`0.00000000°` offset, `4,964` valid cells) |
| [generate_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py) | **`0`** | Output JSON matches `matched_samples_dq_summary.json` (`True`) **AND all 3 CSV files match SHA-256 bit-for-bit**: |

### Exact SHA-256 Reproducibility Hashes

| Artifact | Bytes | Observed SHA-256 (Both Repo Copy & Fresh Isolated Run) | Match? |
|---|---:|---|---|
| [matched_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_cases.csv) | `32,637,049` | `fa86f7920a3015328d99710d18ec5cf774f8a52d126045bc74a53754906deaa1` | **EXACT MATCH** |
| [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv) | `2,242` | `62f9775961adba3aec4aa5c5da9f68d49f1140c0b5b40ed67ffbd25eb26676a8` | **EXACT MATCH** |
| [excluded_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/excluded_cases.csv) | `11,044` | `ea6da9a960e529e2c69bf7ad7fbca005691d117cd34e75c9682fcaa40b4a7c7b` | **EXACT MATCH** |

---

## 3. Tests Not Implemented / Missing Coverage (`AUD-007`, `AUD-015`, Phase 1+)

- **Phase 0 Untested Paths:** Lead `9 -> 10` (`MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`), `TRUNCATED_OR_MISSING_FORECAST_STEP`, `MIXED_SPATIAL_GRID_IN_WINDOW`, mixed `issue_utc`/member rejection (`AUD-006`), coordinate-mismatch `ValueError` in `check_spatial_alignment.py`, `p01..p04` + ensemble stats traceability inside pytest, `check_time_alignment` / `check_spatial_alignment` CLI integration tests, and year-boundary missing-date tests (`AUD-016`).
- **Phase 1+ Tests (`0` implemented):** No configuration, schema, API routing, FastAPI healthcheck, error handler, DB connection, or ML pipeline tests exist because Phase 1 has not been authorized or started.
