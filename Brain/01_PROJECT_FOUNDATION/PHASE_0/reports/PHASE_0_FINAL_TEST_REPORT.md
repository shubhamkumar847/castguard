# CASTGUARD — Phase 0 Final Test and Verification Report

**Test Date:** `2026-12-02` *(Final Run Post-Code Freeze)*  
**Python Environment:** `D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe` (`Python 3.11.9`, `pytest==9.2.0`)  
**Dependency Integrity Check (`pip check`):** Exit code **`0`** (`No broken requirements found.`)

---

## 1. Automated Verification Run Summary (Executed After Final Edit)

| Verification Command | Exit Code | Cases | Result | Timing | Notes |
|---|---:|---:|---|---|---|
| `.venv\Scripts\python.exe -m pip check` | `0` | — | **PASS** | — | All `24` packages clean (`22` runtime/test packages in `requirements.txt`) |
| `inspect_phase0_samples.py` | `0` | `1` NetCDF + `23` GRIB2 | **PASS** | `11.022s` | `0` corrupt GRIB2 messages, `4,964` valid cells/day |
| `check_time_alignment.py` | `0` | `17` leads + `21` subsets | **PASS** | `1.668s` | `9` valid Leads (`1–9`), `8` rejected (`0, 10–16`), `00Z vs 03Z` `MAE=1.326 mm` |
| `check_spatial_alignment.py` | `0` | `129 × 135` grid | **PASS** | `2.019s` | `0.00000000°` offset, `4,964` valid cells, mask invariance `True` |
| `generate_matched_samples.py` (repo & isolated scratch) | `0` | `12` events / `59,568` rows | **PASS** | `16.975s` | Exact SHA-256 repro across `3` CSVs; `9,561` India clamps (`-0.09 mm`) |
| `pytest backend\model_training\tests -v` *(Default `%TEMP%`)* | `0` | `23` | **23 passed, 0 failed, 0 skipped** | `35.83s` *(process `36.53s`)* | Passes cleanly without `--basetemp` workaround (`AUD-001` resolved) |
| `pytest backend\model_training\tests -v --basetemp=<SCRATCH>` | `0` | `23` | **23 passed, 0 failed, 0 skipped** | `33.46s` *(process `34.11s`)* | Identical `23/23` pass in isolated scratch temporary dir |
| Manifest & Hash Verification (`access_manifest.json`) | `0` | `46` unique files | **PASS** | — | `252,168,389` bytes exact; `0` SHA-256 mismatches |
| `git -C "D:\Jalpaiguri Hackathon" status --short` | `0` | `9` paths | **PASS** | — | `0` protected raw, processed, `.env`, or backup paths exposed |

---

## 2. Reproducibility Checksum Verification (`3 / 3` Deterministic CSVs Match)

| Artifact | Size (Bytes) | Verified SHA-256 (Repo & Isolated Scratch Run Match) |
|---|---:|---|
| [matched_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_cases.csv) | `32,637,049` | `fa86f7920a3015328d99710d18ec5cf774f8a52d126045bc74a53754906deaa1` |
| [matched_events_summary.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_events_summary.csv) | `2,242` | `62f9775961adba3aec4aa5c5da9f68d49f1140c0b5b40ed67ffbd25eb26676a8` |
| [excluded_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/excluded_cases.csv) | `11,044` | `ea6da9a960e529e2c69bf7ad7fbca005691d117cd34e75c9682fcaa40b4a7c7b` |

---

## 3. Complete `23`-Test Suite Case Listing

1. `test_phase0_inspection.py::test_inspect_rejects_missing_file` — **PASSED**
2. `test_phase0_inspection.py::test_inspect_rejects_unsupported_signature` — **PASSED**
3. `test_phase0_inspection.py::test_inspect_rejects_missing_vars_netcdf` — **PASSED**
4. `test_phase0_inspection.py::test_inspect_rejects_corrupt_netcdf` — **PASSED**
5. `test_phase0_inspection.py::test_cli_exits_nonzero_on_missing_raw_dir` — **PASSED**
6. `test_phase0_inspection.py::test_inspect_imd_netcdf_missing_value_fallback_without_fillvalue` — **PASSED** *(`AUD-011`)*
7. `test_phase0_inspection.py::test_run_inspection_end_to_end_lightweight_copy` — **PASSED** *(`AUD-007`)*
8. `test_phase0_matched_samples.py::test_matched_samples_determinism_all_members_and_exclusions` — **PASSED** *(`AUD-001`, `AUD-006`, `AUD-007`, `AUD-009`)*
9. `test_phase0_matched_samples.py::test_full_phase0_processed_dataset_integrity_and_missing_year_guard` — **PASSED** *(`AUD-001`, `AUD-016`)*
10. `test_phase0_spatial_alignment.py::test_extract_aligned_india_subgrid_flips_latitude_orientation` — **PASSED**
11. `test_phase0_spatial_alignment.py::test_cosine_weighted_mean_respects_mask_and_latitude` — **PASSED**
12. `test_phase0_spatial_alignment.py::test_extract_aligned_india_subgrid_error_branches_and_lon_wrapping` — **PASSED** *(`AUD-007`, `AUD-015`)*
13. `test_phase0_spatial_alignment.py::test_compute_cosine_weighted_mean_raises_on_empty_mask` — **PASSED** *(`AUD-007`)*
14. `test_phase0_spatial_alignment.py::test_load_imd_grid_and_mask_missing_value_fallback` — **PASSED** *(`AUD-015`)*
15. `test_phase0_spatial_alignment.py::test_run_spatial_alignment_check_on_real_samples` — **PASSED** *(`AUD-015`)*
16. `test_phase0_time_alignment.py::test_exact_lead1_match_and_noncausal_rejection` — **PASSED**
17. `test_phase0_time_alignment.py::test_quantization_clamp_and_excessive_negative_rejection` — **PASSED**
18. `test_phase0_time_alignment.py::test_lead9_valid_vs_lead10_boundary_and_truncated_rejection` — **PASSED** *(`AUD-007`)*
19. `test_phase0_time_alignment.py::test_mixed_spatial_grid_in_window_rejected` — **PASSED** *(`AUD-007`)*
20. `test_phase0_time_alignment.py::test_mixed_issue_member_duplicate_and_non00z_guards` — **PASSED** *(`AUD-006`, `AUD-007`)*
21. `test_phase0_time_alignment.py::test_binary_grib2_mixed_cycle_and_member_guards` — **PASSED** *(`AUD-006`, `AUD-007`)*
22. `test_phase0_time_alignment.py::test_year_boundary_missing_imd_date_resilience` — **PASSED** *(`AUD-016`)*
23. `test_phase0_time_alignment.py::test_run_time_alignment_check_on_real_samples` — **PASSED** *(`AUD-015`)*

> **Technical Verification vs Scientific Approval:** Passing all `23` tests validates software correctness, causality enforcement, deterministic reproducibility, and data integrity. It does **not** grant Project Owner sign-off on `C1–C5` or prove statistical/ML skill.
