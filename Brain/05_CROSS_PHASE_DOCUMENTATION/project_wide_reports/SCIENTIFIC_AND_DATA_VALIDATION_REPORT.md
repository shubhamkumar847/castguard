# CASTGUARD — Independent Scientific and Data Validation Report

**Audit Date:** `2026-12-02`  
**Scope:** Independent Verification of Raw Sources, Manifest SHA-256 Checksums, GRIB2/NetCDF Decoding, Causal `03Z–03Z` Time Alignment, Spatial Lattice Registration, Matched Sample Math, Exclusions, and Statistical Limits

---

## 1. Data Source Integrity Verification

| Check | Ground Truth Observed Directly by Audit | Verification Status |
|---|---|---|
| Raw files on disk (`data/raw/phase0_samples/`) | **`47` physical files (`252,177,001` bytes):** `1` IMD NetCDF (`ind2019_rfp25.nc`, `25,431,832 B`), `23` GEFSv12 `.grib2`, `22` manifest `.idx`, `1` untracked `cfgrib` `.5b7b6.idx` (`8,612 B`) | **Verified** (`AUD-005` tracks untracked `.5b7b6.idx`) |
| `access_manifest.json` integrity | `47` list rows mapping to **`46` unique files (`252,168,389` bytes)** because `Days_1-10__apcp_sfc_2019070900_c00.grib2.idx` (`5,962 B`) is duplicated. **0 SHA-256 mismatches, 0 byte mismatches, 0 missing disk files.** | **Verified with `AUD-005` manifest duplicate** |
| All `23` GEFSv12 GRIB2 files | Read message-by-message via `eccodes`: all `23` open cleanly (`mc > 0`), `0` corrupt messages, `0` missing grid values (`numberOfMissing = 0`), `edition=2`, `shortName='tp'`, `units='kg m**-2'`, `stepType='accum'`, `dataTime=0` (`00 UTC`). | **PASS** |
| IMD `ind2019_rfp25.nc` | Read via `netCDF4`: `NETCDF3_CLASSIC`, `RAINFALL` shape `(365, 129, 135)`, `mm`, `_FillValue=-999.0`, constant `4,964` valid Indian mainland cells/day (`12,451` masked `-999.0` cells/day), `0` NaNs, `0` negative valid values, max **`487.104980 mm`** (`ind2019_rfp25.nc` annual max; `matched_cases.csv` July 8–14 max `374.2556 mm`). | **PASS** |

---

## 2. Temporal Alignment & Causality Audit

1. **Issue-Time Causality (`t0`):** Validated strict boundary rule: for `00 UTC` forecast $I$, Lead $k$ requires window `[24(k-1)+3, 24k+3]h`. Same-day Lead `0` spans `[-21, +3]h` (21 hours prior to `t0`) and is cleanly rejected (`NON_CAUSAL_PRE_ISSUE_WINDOW`).
2. **Valid Horizon Verification (`Lead Days 1–9`):** Independently confirmed `Days:1-10` provides `(h, h+3)` and `(h, h+6)` overlapping pairs through `240h`, supporting exact `03:00–03:00 UTC` windows `[3,27]h` through `[195,219]h` (`9` valid leads on full `2019070900 c00`), while Leads `10–16` (`219–387h`) are rejected (`MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`).
3. **GRIB2 Quantization Clamping Deep Check (`AUD-006` Finding):**
   - Independently swept **every `(h, h+6) - (h, h+3)` subtraction across all `23` GRIB2 files**: worst global residual is **`-0.100000 mm`** (strictly inside `-0.15 mm` safety guard).
   - Across the **60 member-lead evaluations** in `matched_cases.csv`, `matched_samples_dq_summary.json` logs `3,210,427` global clamp events (`721×1440` grid), **WHEREAS audit measurement inside the `4,964` valid Indian mainland cells finds exactly `9,561` clamp events (`3.21%`) and a worst pre-clamp difference of `-0.090000 mm`**.
4. **3-Hour Shift Error Sensitivity (`00Z` vs `03Z`):** Confirmed `time_alignment_report.json` Lead 1 metrics (`MAE = 1.325935 mm`, `max = 86.150000 mm`, `411` India bbox cells differing `> 10 mm`).
5. **Untested & Vulnerable Horizon/Cycle Cases (`AUD-006`, `AUD-007`, `AUD-016`):**
   - Multi-member `c00..p04` matching ran **only on Leads `1–4` (`0–102h`)**; Leads `5–9` were verified on single control member `2019070900 c00` only (`AUD-009`).
   - `lead_day = req_end_h // 24` silently fails on non-`00 UTC` cycles if operational `noaa-gefs-pds` is used under `C1` (`AUD-006`).
   - Late-December multi-day leads crossing into Jan 1 trigger unhandled `KeyError` on single-year IMD dicts (`AUD-016`).

---

## 3. Spatial Alignment & Domain Boundaries

- **Exact `0.25°` Grid Match:** Reversing GEFSv12 N->S latitudes (`90.0° -> -90.0°`) onto IMD `6.5°N -> 38.5°N` (`rows 206..334`) and slicing `66.5°E -> 100.0°E` (`cols 266..400`) matches IMD at `0.00000000°` offset without interpolation (`4,964 / 17,415` cells valid = `28.50%`; outer edges `0` valid cells).
- **Transboundary & Basin Limitations:**
  - Zero basin/sub-basin shapefiles or GeoJSON vectors exist (`basin_boundary_file_present: false`).
  - IMD masks all non-Indian territory (`-999.0`), leaving **`32.1%` masked** (`26/81`) in `26–28°N, 88–90°E` and **`49.9%` masked** (`462/925`) in `24–30°N, 88–97°E`. River-basin early warning in Himalayan/NE catchments cannot rely on IMD alone without explicit transboundary verification policy (`C3`).

---

## 4. Matched Sample Traceability, Statistics & Exclusions

- **Dataset Dimensions:** `matched_cases.csv` (`32,637,049 B`) contains **`59,568`** rows, `29` columns, `59,568` unique `case_id`s, `0` NaNs, `0` negative observations/forecasts (`obs_min=0.0`, `obs_max=374.2556 mm`, `fcst_ens_mean_max=240.286 mm`).
- **Complete 100% Member-Lead Independent Audit (Beyond Original Unit Test):**
  - Unlike `test_phase0_matched_samples.py` (which only checked 5 spot cases on `c00` and `obs_imd`), our independent audit re-decoded **all 15 `subset_0_102h` GRIB2 files (`c00`, `p01..p04`)** directly via `eccodes` and compared every single value against `matched_cases.csv`:
    - Maximum absolute error across all **`297,840`** (`59,568 × 5`) forecast member-cell pairs = **`0.000000 mm`** (max float deviation < `5e-7`, 4-decimal formatted).
    - Maximum absolute error across all `59,568` `obs_imd_mm` rows against raw `ind2019_rfp25.nc` = **`0.000050 mm`** (exact `f"{:.4f}"` rounding precision).
    - Maximum formula error across all `59,568` rows: `ens_mean` = `0.000000`, `ens_std` (`ddof=1`) = `0.000050`, `ens_iqr` = `0.000000`, `fcst_error` = `0.000100`, `abs_error` = `0.000000`.
- **Exclusions (`excluded_cases.csv`, `60` rows):**
  - Account for `3` core Lead `0` + `3` core Lead `5` + `12` spatial masks (`12 × 12,451 = 149,412` cell-events) + `12` `full_run_c00_2019070900` (`5` valid Leads `5–9` outside 5-member scope + `7` Leads `10–16` `MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`) + `30` `wednesday_extra_members` (`6` Lead 0 + `6` Lead 1 extra-member exclusions + `18` truncated Leads `2–4` for `p05..p10`). *(Asymmetry noted in `AUD-009`.)*
- **Independence Warning & Scientific Limitations:**
  - `59,568` rows represent **`12` forecast-lead events** across only **`3` consecutive daily cycles (`2019-07-08..10 00Z`)**, **`6` unique IMD calendar dates (`2019-07-09..14`)**, and essentially **`1` correlated July 2019 monsoon spell** across `4,964` spatially IDW-smoothed grid cells. They establish **pipeline feasibility only**—zero ML readiness, zero statistical independence, and zero predictive skill (`P(BUST)` labels not yet generated because `tau` threshold `C4` is unapproved).
