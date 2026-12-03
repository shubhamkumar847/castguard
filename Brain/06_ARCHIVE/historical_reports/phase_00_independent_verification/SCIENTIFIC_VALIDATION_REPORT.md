# Phase 0 Independent Scientific Validation Report

**Audit Date:** 2026-12-02  
**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Scope Audited:** Candidate Data Sources, Time Alignment & Causality, Spatial Alignment, Sample Independence, Lead-Time Constraints, and Open Human Decisions (`C1–C5`)  

---

## 1. Data Source Validity

### GEFSv12 Reforecast (`s3://noaa-gefs-retrospective`)
- **Locally Verified Facts:** Direct `eccodes` inspection of all `23` GRIB2 files confirms `edition=2`, `shortName='tp'`, `units='kg m**-2'` (`== mm`), `stepType='accum'`, `dataTime=0` (`00 UTC`), `perturbationNumber` `0..4` across `2019-07-08`, `2019-07-09`, `2019-07-10`, and `5..10` on Wednesday `2019-07-10` (`subset_0_30h` confirming `11`-member Wednesday configuration). `Days_1-10` uses a `0.25°` (`721 × 1440`) grid; `Days_10-16` coarsens to `0.50°` (`361 × 720`).
- **Slide Deck Discrepancy Confirmed Validly Caught:** [CASTGUARD_HexArk_v2  final 2026.pdf](file:///D:/Jalpaiguri%20Hackathon/CASTGUARD_HexArk_v2%20%20final%202026.pdf) states *"GEFS v12 uses 31 members"*, which applies to operational GEFSv12 (`noaa-gefs-pds`, Sep 23, 2020+), **not** the 2000–2019 GEFSv12 Reforecast (5 members daily, 11 on Wednesdays). Phase 0 docs properly flag this distinction.
- **GRIB2 Metadata Traps Verified:** `typeOfProcessedData` is `'cf'` even on `p01..p10`, and `numberOfForecastsInEnsemble` reports `20` on `0-3`/`0-6` of `c00` vs `10` on later steps. Relying on `perturbationNumber` rather than `typeOfProcessedData` or `numberOfForecastsInEnsemble` is scientifically required.
- **Unverified from Local Evidence Alone:** Multi-year `2000–2019` completeness, non-`apcp_sfc` variables (`pwat_eatm`, `cape_sfc`), Wednesday `Days:10-35`, and operational `noaa-gefs-pds` files (only 3 July 2019 dates of `apcp_sfc` exist locally).

### IMD 0.25° Daily Gridded Rainfall (`ind2019_rfp25.nc`)
- **Locally Verified Facts:** `NETCDF3_CLASSIC`, `TIME=365` (`2019-01-01`..`2019-12-31` calendar labels), `LATITUDE=129` (`6.5°N..38.5°N` ascending), `LONGITUDE=135` (`66.5°E..100.0°E` ascending), `RAINFALL` (`float32`, `units='mm'`, `_FillValue=-999.0`, `missing_value=-999.0`), `4,964` valid Indian mainland cells/day (`12,451` masked/day, constant across all 365 days), valid range `0.000`–`487.105 mm`.
- **Unverified from Local Evidence Alone:** Years `1901–2018` and `2020–2025` NetCDF schemas and Pai et al. (2014) station counts (external PDF was in scratch, not repository).
- **Governance:** Protected by `.gitignore` on raw `.nc` and `matched_cases.csv`; no `.git` repo initialized yet (`AUD-002`) and `matched_events_summary.csv` derived stats lack explicit clearance (`AUD-008`).

---

## 2. Time Alignment & Causality Audit (Stage D)

### Verified Temporal Physics & Matching Rule
1. **IMD Window:** Calendar date label $D$ represents 24-h rainfall ending `08:30 IST` on $D$, i.e., **`[(D-1) 03:00 UTC, D 03:00 UTC)`**.
2. **GEFSv12 `apcp_sfc` Structure:** In `Days:1-10`, GRIB2 messages occur in overlapping pairs `(h, h+3)` and `(h, h+6)` for `h = 0, 6, 12, ...` (`0-3`, `0-6`, `6-9`, `6-12`, ..., `234-237`, `234-240`). In `Days:10-16`, messages are contiguous 6-h bins `240-246`, ..., `378-384`.
3. **Why `eccodes` is Mandatory:** `cfgrib.open_datasets()` collapses `(h, h+3)` and `(h, h+6)` along `endStep` only, hiding `startStep`. Direct `eccodes` reading is required.
4. **De-accumulation & Quantization Residuals:** For lead day $k \in \{1..9\}$ (`[24(k-1)+3, 24k+3]`), the first 3-h slice `[24(k-1)+3, 24(k-1)+6]` requires `(24(k-1), 24(k-1)+6) - (24(k-1), 24(k-1)+3)`. Independent inspection of **every single `(h, h+6) - (h, h+3)` pair across all 23 GRIB2 files** confirms the minimum raw difference anywhere globally or in India is **`-0.100000 mm`** (caused by GRIB2 `decimalScaleFactor` alternating between `1` and `2`), strictly within the `-0.15 mm` tolerance before clamping `[-0.15, 0)` to `0.0`.
5. **Why `00Z–00Z` Fails:** Independent recomputation on `2019070900 c00` Lead 1 confirms naive `[0, 24]h` vs exact `[3, 27]h` produces `MAE = 1.325935 mm`, max cell difference **`86.150000 mm`**, and **`411` cells differing by `> 10 mm`** across the `129×135` India box.

### Independent Case-Level Time Audit Table

| Case / Horizon | Issue Time (`t0`) | Target Valid Start (UTC) | Target Valid End (UTC) | Lead Day | IMD Date Label | Causal (`Start >= t0`)? | Correct Match? | Independent Evidence & Segment Partition |
|---|---|---|---|---:|---|---|---|---|
| `2019070900 c00` L00 | `2019-07-09T00:00Z` | `2019-07-08T03:00Z` | `2019-07-09T03:00Z` | 0 | `2019-07-09` | **NO** (`-21h` pre-issue) | **REJECTED** | `NON_CAUSAL_PRE_ISSUE_WINDOW`; 21h precedes `t0` |
| `2019070800 c00` L01 | `2019-07-08T00:00Z` | `2019-07-08T03:00Z` | `2019-07-09T03:00Z` | 1 | `2019-07-09` | **YES** (`+3h >= t0`) | **VALID** | `[3,27]h` = `(0-6)-(0-3)` + `6-12` + `12-18` + `18-24` + `24-27` |
| `2019070900 c00` L01 | `2019-07-09T00:00Z` | `2019-07-09T03:00Z` | `2019-07-10T03:00Z` | 1 | `2019-07-10` | **YES** (`+3h >= t0`) | **VALID** | `[3,27]h`; exact 5-segment partition; raw `c00` match checked |
| `2019070800 c00` L03 | `2019-07-08T00:00Z` | `2019-07-10T03:00Z` | `2019-07-11T03:00Z` | 3 | `2019-07-11` | **YES** (`+51h >= t0`) | **VALID** | `[51,75]h` = `(48-54)-(48-51)` + `54-60` + `60-66` + `66-72` + `72-75` |
| `2019071000 c00` L04 | `2019-07-10T00:00Z` | `2019-07-13T03:00Z` | `2019-07-14T03:00Z` | 4 | `2019-07-14` | **YES** (`+75h >= t0`) | **VALID** | `[75,99]h` = `(72-78)-(72-75)` + `78-84` + `84-90` + `90-96` + `96-99` |
| `2019070800 c00` L05 (`0-102h`) | `2019-07-08T00:00Z` | `2019-07-12T03:00Z` | `2019-07-13T03:00Z` | 5 | `2019-07-13` | YES | **REJECTED** | `TRUNCATED_OR_MISSING_FORECAST_STEP` (`[99,123]h` stops at `102h`) |
| `2019070900 c00` L09 (full) | `2019-07-09T00:00Z` | `2019-07-17T03:00Z` | `2019-07-18T03:00Z` | 9 | `2019-07-18` | **YES** (`+195h >= t0`) | **VALID** | `[195,219]h` = `(192-198)-(192-195)` + `198-204` + `204-210` + `210-216` + `216-219` *(c00 only locally)* |
| `2019070900 c00` L10 (full) | `2019-07-09T00:00Z` | `2019-07-18T03:00Z` | `2019-07-19T03:00Z` | 10 | `2019-07-19` | YES | **REJECTED** | `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE` (`Days:1-10` stops at `240h`; `Days:10-16` starts `240-246h`) |
| `2019070900 c00` L16 (full) | `2019-07-09T00:00Z` | `2019-07-24T03:00Z` | `2019-07-25T03:00Z` | 16 | `2019-07-25` | YES | **REJECTED** | `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE` (6-hourly only, also `0.50°` grid) |

- **Time-Alignment Code Risks (`AUD-006`):** `check_time_alignment.py` lacks assertions rejecting multi-`issue_utc`/multi-member GRIB2 mixtures inside `read_grib2_step_metadata` / `load_grib2_values_map`, and `lead_day = req_end_h // 24` assumes `00 UTC` issuance.

---

## 3. Spatial Alignment Audit (Stage E)

- **Coordinate Equality Verified:** After reversing GEFSv12 rows `206..334` (`38.5°N -> 6.5°N` flipped to `6.5°N -> 38.5°N`) and slicing longitudes `266..400` (`66.5°E..100.0°E`), `np.array_equal(gefs_lats[lat_idx], imd_lats)` and `np.array_equal(gefs_lons[lon_idx], imd_lons)` both evaluate `True` (`0.00000000°` offset).
- **Mask & Domain Coverage:** `4,964 / 17,415` cells (`28.50%`) are valid Indian mainland points across all 365 days of 2019; `12,451` cells are `-999.0`. Outer bounding-box rows/columns contain `0` valid cells.
- **Crucial Scientific Caveat — Grid Alignment != Hydrological Basin Readiness:**
  1. Exact lattice coincidence validates **grid-cell-to-grid-cell comparison over Indian mainland** only; it does **not** automatically establish river-basin mean verification.
  2. No basin or sub-basin boundary polygon exists in the repository.
  3. IMD excludes all non-Indian territory (`32.1%` masked in the `26–28°N, 88–90°E` North Bengal/Sikkim/Bhutan box; `49.9%` masked in the `24–30°N, 88–97°E` Brahmaputra box). Transboundary Himalayan/Northeast river basins cannot be verified accurately with IMD alone.
  4. **Co-located cell mismatch sensitivity ("double penalty"):** At `0.25°` cell scale, small storm displacement yields large cellwise errors (e.g., `cellwise_mae = 12.273 mm`, `max_abs = 213.151 mm` on `2019070900 c00` L1) even when All-India mean is close (`15.318` vs `13.668 mm`).

---

## 4. Matched Sample Validity & Sample Independence (Stage F & I)

- **Verified Dataset Properties (`matched_cases.csv`):** `59,568` rows, `29` columns, `59,568` unique `case_id`s, `0` NaNs, `0` negatives, exact member statistics (`ens_mean`, `ens_std` `ddof=1`, `ens_min`, `ens_max`, `ens_iqr`), and `100%` SHA-256 reproducibility (`fa86f792...`).
- **Critical Sample Independence Assessment:**
  - Unique `issue_time_utc` initialization cycles: **`3`** (`2019-07-08T00Z`, `2019-07-09T00Z`, `2019-07-10T00Z`).
  - Unique `(issue_time, lead_day)` forecast events: **`12`** (`3` cycles × `4` leads `1..4`).
  - Unique IMD calendar verification dates: **`6`** (`2019-07-09` through `2019-07-14`). Dates `2019-07-10` (2×), `2019-07-11` (3×), `2019-07-12` (3×), and `2019-07-13` (2×) appear repeatedly across consecutive issue dates.
  - Grid-cell rows per event: **`4,964`** (spatially smooth via IMD's `1.5°` radius Shepard IDW interpolation).
  - **Independent forecast episodes:** Effectively **`1` July 2019 monsoon spell across `3` correlated daily initializations** — **NOT `59,568` independent cases**.
  - **Consequence:** This dataset proves **pipeline feasibility only**. Using these `59,568` rows for LightGBM training, threshold selection, or random row-wise cross-validation would severely overfit spatial and synoptic autocorrelation. Chronological multi-year replay is mandatory in Phase 1.
- **Exclusion Consistency Check (`excluded_cases.csv`, `60` entries):**
  - Accounting matches `core_5member_subset` (`3` Lead 0 + `3` Lead 5), `full_run_c00_2019070900` (`5` time-valid `c00` Leads 5–9 + `7` time-invalid Leads 10–16), `spatial_mask` (`12` events × `12,451` = `149,412` cell-events), and `wednesday_extra_members` (`6` Lead 1 time-valid extra-member exclusions + `6` Lead 0 + `18` truncated Leads 2–4).
  - Note asymmetric exclusion logging (`AUD-009`) and the fact that **multi-member ensemble Leads `5–9` remain untested in `0.6`** (only `c00` was downloaded beyond `102h`).

---

## 5. Open Decisions & Scientific Risks (`C1–C5` Unresolved)

All five Project Owner gates remain **UNRESOLVED**:
1. **`C1` (Forecast Archive & Member Scope):** GEFSv12 Reforecast (`2000–2019`, `5` daily members, `00 UTC`) vs Operational GEFSv12 (`noaa-gefs-pds`, Sep 23, 2020–present, `31` members, `4` cycles/day).
2. **`C2` (Lead Horizon Cap):** Confirm capping IMD-verified daily `P(BUST)` at **Lead Days 1–9 (`003–219 h`)**.
3. **`C3` (Spatial Unit & Basin Boundary):** Approve Indian mainland `0.25°` grid cells, OR supply authoritative Indian basin polygon(s), OR add NASA GPM IMERG (requires Earthdata credentials) for transboundary basins.
4. **`C4` (Approved Bust Threshold $\tau$):** Define exact forecast-error target and threshold $\tau$ before generating supervised labels.
5. **`C5` (IMD Governance & Derived Summaries):** Confirm non-redistribution compliance (`matched_cases.csv` + clarification for `matched_events_summary.csv`) and research-only vs commercial licensing.
