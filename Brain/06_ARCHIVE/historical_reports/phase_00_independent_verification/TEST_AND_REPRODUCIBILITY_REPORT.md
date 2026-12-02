# Phase 0 Independent Test and Reproducibility Report

**Audit Date:** 2026-12-02  
**Workspace:** `D:\Jalpaiguri Hackathon`  
**Python Environment:** `.venv\Scripts\python.exe` (`Python 3.11.9`, `pytest==9.2.0`, `eccodes==2.50.1`, `netCDF4==1.7.5.1.post1`, `xarray==2026.9.0`, `cfgrib==0.9.15.1`, `numpy==2.4.6`, `pandas==3.1.2`, `scipy==1.17.1`)  

---

## 1. Pytest Suite Execution Comparison (Default `%TEMP%` vs `D:\` `--basetemp`)

### Run 1 — Default System `%TEMP%` (`C:\Users\RUPANJAN\AppData\Local\Temp`, `0.02 GB` free)
- **Command:**
  `D:\Jalpaiguri Hackathon\.venv\Scripts\pytest.exe D:\Jalpaiguri Hackathon\backend\model_training\tests -v -o cache_dir=<TEMP>\ptcache`
- **Exit Code:** `1` (**FAILED**)
- **Counts:** `9 passed`, **`1 failed`**, `0 skipped`, `0 warnings`, elapsed `9.69s`.
- **Failure Detail:** `test_matched_samples_are_deterministic_and_trace_to_raw_sources` raised `OSError: [Errno 28] No space left on device` inside `generate_matched_samples.py:221`/`310` while attempting to write `2 × 32.64 MB` (`~65.3 MB`) of CSV files into `C:\...\Temp\pytest-of-RUPANJAN\...`.
- **Audit Finding:** Tracked as `AUD-001` (`HIGH`). The previous `10 passed in 74.69s` claim depended on transient `C:\` free space that no longer exists once temp caches accumulate.

### Run 2 — Isolated Temp Directory on `D:\` (`48.44 GB` free)
- **Command:**
  `$b="D:\_audit_pt_tmp"; $c="D:\_audit_pt_cache"; New-Item -ItemType Directory -Force -Path $b,$c | Out-Null; try { & "D:\Jalpaiguri Hackathon\.venv\Scripts\pytest.exe" "D:\Jalpaiguri Hackathon\backend\model_training\tests" -v --basetemp="$b" -o "cache_dir=$c" } finally { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $b,$c }`
- **Exit Code:** `0` (**PASSED**)
- **Counts:** `10 passed`, `0 failed`, `0 skipped`, `0 warnings`, elapsed `36.53s`.

### Test-Case Verification Matrix

| Test File | Test Case | Command Used | Actual Result (Run 1: C:\ `%TEMP%` / Run 2: D:\ `--basetemp`) | Previous Reported Result | Match? |
|---|---|---|---|---|---|
| `test_phase0_inspection.py` | `test_inspect_rejects_missing_file` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_inspection.py` | `test_inspect_rejects_unsupported_signature` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_inspection.py` | `test_inspect_rejects_missing_vars_netcdf` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_inspection.py` | `test_inspect_rejects_corrupt_netcdf` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_inspection.py` | `test_cli_exits_nonzero_on_missing_raw_dir` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_matched_samples.py` | `test_matched_samples_are_deterministic_and_trace_to_raw_sources` | Run 1 (`C:\`) / Run 2 (`D:\`) | **`FAILED (Errno 28)`** / **`PASSED`** | `PASSED` | **Partial (`AUD-001`)** |
| `test_phase0_spatial_alignment.py` | `test_extract_aligned_india_subgrid_flips_latitude_orientation` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_spatial_alignment.py` | `test_cosine_weighted_mean_respects_mask_and_latitude` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_time_alignment.py` | `test_exact_lead1_match_and_noncausal_rejection` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |
| `test_phase0_time_alignment.py` | `test_quantization_clamp_and_excessive_negative_rejection` | Run 1 & Run 2 (`pytest`) | `PASSED` / `PASSED` | `PASSED` | Yes |

### Scientific Coverage Critique of Existing Tests (`AUD-007`)
- Passing the 10 tests **does not** independently guarantee full scientific validation because:
  1. `test_phase0_time_alignment.py` tests only synthetic Lead `0` and Lead `1`; it omits Lead `9 -> Lead 10` (`240h` / `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`), `TRUNCATED_OR_MISSING_FORECAST_STEP`, and `MIXED_SPATIAL_GRID_IN_WINDOW`.
  2. `test_phase0_spatial_alignment.py` omits coordinate-mismatch error assertions and real `ind2019_rfp25.nc` mask checks.
  3. `test_phase0_matched_samples.py` verifies `fcst_c00_mm` and `obs_imd_mm` against raw files, **but skips verifying `fcst_p01_mm..fcst_p04_mm`, ensemble mean/std/min/max/IQR, and `excluded_cases.csv`**. *(Note: our independent Stage F Python audit directly verified all 59,568 rows of these columns against recomputed values.)*

---

## 2. Read-Only Temp-Directory Re-Execution of All 4 Pipeline Scripts

All four scripts were executed cleanly against real raw inputs (`data/raw/phase0_samples/`) with output flags pointed strictly into an isolated temporary directory (`cg_audit_*`), modifying zero project files:

| Script | Exact Temp-Dir Invocation | Exit Code | Hash / Output Verification |
|---|---|---:|---|
| `inspect_phase0_samples.py` | `--report-out <TEMP>\struct.json` | `0` | Inspected `ind2019_rfp25.nc` + `23` GRIB2 files (`0` corrupt, `0` missing) |
| `check_time_alignment.py` | `--report-out <TEMP>\time.json` | `0` | `9` valid / `8` rejected (`2019070900 c00`), `21` subsets, `00Z vs 03Z` check |
| `check_spatial_alignment.py` | `--report-out <TEMP>\spatial.json` | `0` | `0.00000000°` offset, `4,964` valid cells, Lead-1 metrics verified |
| `generate_matched_samples.py` | `--processed-dir <TEMP>\proc --reports-dir <TEMP>\rep` | `0` | Exact byte-for-byte SHA-256 match across all 3 CSV outputs (see below) |

---

## 3. Determinism & SHA-256 Hash Comparison

### Processed & Exclusion CSV Outputs

| Artifact | Original Repo SHA-256 | Independent Audit Temp-Run SHA-256 | Match? |
|---|---|---|---|
| `data/processed/phase0/matched_cases.csv` (`32,637,049 B`) | `fa86f7920a3015328d99710d18ec5cf774f8a52d126045bc74a53754906deaa1` | `fa86f7920a3015328d99710d18ec5cf774f8a52d126045bc74a53754906deaa1` | **EXACT MATCH** |
| `data/processed/phase0/matched_events_summary.csv` (`2,242 B`) | `62f9775961adba3aec4aa5c5da9f68d49f1140c0b5b40ed67ffbd25eb26676a8` | `62f9775961adba3aec4aa5c5da9f68d49f1140c0b5b40ed67ffbd25eb26676a8` | **EXACT MATCH** |
| `data/reports/phase0/excluded_cases.csv` (`11,044 B`) | `ea6da9a960e529e2c69bf7ad7fbca005691d117cd34e75c9682fcaa40b4a7c7b` | `ea6da9a960e529e2c69bf7ad7fbca005691d117cd34e75c9682fcaa40b4a7c7b` | **EXACT MATCH** |

### Raw Sample Manifest Integrity (`access_manifest.json`)
- Verified all `47` manifest entries on disk: `0` SHA-256 mismatches, `0` byte-size mismatches, `0` missing files.
- **Discrepancy (`AUD-005`):** `47` manifest rows map to **`46` unique files** (`23` `.grib2` + `22` `.idx` + `1` `.nc`; `252,168,389` unique bytes) because `Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` (`5,962 B`) is duplicated. Additionally, `Days_1-10__apcp_sfc_2019070900_c00.grib2.5b7b6.idx` (`8,612 B`) sits untracked on disk.

---

## 4. Tests Not Executed & Reasons

- **None skipped or omitted** among existing Phase 0 scripts and tests: all `4` scripts and all `10` unit/integration tests were executed safely via isolated temp directories (`D:\_audit_pt_tmp` and `cg_audit_*`).
- **Out-of-scope / not executed by design:** Live multi-year downloads (2000–2019) and operational `noaa-gefs-pds` / IMD `2024–2025` downloads were intentionally NOT executed under read-only Phase 0 audit rules.
