# CASTGUARD Point-Scale Dataset v1 & Exploratory Error Experiment

> **Experiment Label:** `exploratory point-scale retrospective experiment; not operational skill`
>
> **Scope Boundary:** Single IMD/GEFSv12 `0.25°` grid point (`26.5°N, 88.75°E`) only. **NOT** a Teesta basin average. **NO** bust threshold, bust label, `P(BUST)`, operational score, flood probability, or flood warning is defined or emitted. Kept completely separate from the synthetic replay application (`backend/`, `frontend/`).

## Summary

In an exploratory retrospective point-scale experiment at 26.5°N, 88.75°E, a LightGBM L1 regressor estimated absolute rainfall forecast error, defined as |GEFSv12 reforecast c00 rainfall − IMD 0.25° gridded rainfall| for the +3 h to +27 h accumulation window. It used forecast-time GEFS precipitation-accumulation and calendar features, was trained on June–September cases from 2010–2016, selected using 2017 validation data, and evaluated on 244 held-out June–September cases from 2018–2019. On that test set, its MAE for estimating absolute error was 9.64 mm, versus 16.89 mm for the training-set global-median baseline and 16.81 mm for the training-set month-specific-median baseline. This is a retrospective, single-grid-point error-estimation result; it does not establish improved rainfall forecasts, basin-wide or operational skill, or a calibrated probability of a large-error event.

**Supporting reports:** [DATASET_V1_COVERAGE_REPORT.json](../data/DATASET_V1_COVERAGE_REPORT.json) · [EXPLORATORY_MODEL_V1_REPORT.json](../data/EXPLORATORY_MODEL_V1_REPORT.json)

---

## 1. Exact Point, Forecast–Observation Pairing & Time Convention

| Attribute | Definition |
|---|---|
| Grid Point | Exact IMD `0.25°` grid node `26.5°N, 88.75°E` matched to GEFSv12 grid node `26.5°N, 88.75°E` |
| Forecast Product | NOAA GEFSv12 retrospective reforecast `00:00 UTC` control member `c00` total precipitation (`APCP` / `tp`, `kg m^-2` = `mm`) |
| Verification Product | IMD `0.25° × 0.25°` daily gridded rainfall (`indYYYY_rfp25.nc`, `RAINFALL`, `mm`, `missing_value = -999.0`) |
| IMD Day Convention | IMD valid date `D` (`YYYY-MM-DD`) represents the 24-hour accumulation ending `08:30 IST` (`03:00 UTC`) on `D`, i.e., `(D-1)T03:00:00Z` to `DT03:00:00Z` (verified across all 10 annual NetCDF-3 files, `TIME` units `days since 1900-12-31 00:00:00`) |
| GEFSv12 Accumulation Alignment | For `00:00 UTC` issue date `D-1`, total `+3h` to `+27h` precipitation is computed from decoded GRIB2 start/end steps as: `(0-6h - 0-3h) + 6-12h + 12-18h + 18-24h + 24-27h` |
| Target Variable | Continuous absolute forecast error: `abs_error_mm = abs(forecast_mm - observed_mm)` |
| GEFSv12 Decoder | Standard ECMWF `ecCodes 2.50.0` (`python-eccodes`) in approved WSL2 Ubuntu (`~/.venvs/eccodes`); Windows Application Control was not bypassed |
| IMD Decoder | `scipy.io.netcdf_file` (`NetCDF-3 classic`, `CDF\x01`) |
| Byte-Range Transfer | NOAA S3 `.idx` offsets + verified `HTTP 206 Partial Content` byte ranges fetching only the 6 required `APCP` messages (~2.13 MB/date vs ~28.2 MB/date full GRIB2, ~92% reduction); existing full `2019-07-10 00Z` smoke GRIB2 reused after SHA-256 verification |

---

## 2. Coverage, Reduced-Span Justification & Quality Checks

- **Requested ideal span:** June–September 2000–2019 (2,440 daily cases).
- **Actual built span:** June–September **2010–2019** (**1,220 daily cases**; `valid_date_imd` from `2010-06-01` through `2019-09-30`, GEFS `issue_time_utc` from `2010-05-31T00:00:00Z` through `2019-09-29T00:00:00Z`).
- **Reason for reduced coverage:** Empirical pooled NOAA S3 throughput on this connection was ~1.18 MB/s (~2.13 MB/date across the 6 required messages). Downloading 2000–2019 (~5.2 GB GEFS + ~457 MB IMD) was estimated at ~85 min; per the fallback rule, 2010–2019 (~2.6 GB GEFS + ~203 MB IMD, actual build time ~46 min) was built instead.
- **Chronological splits (by valid year, zero overlap):**

| Split | Valid Years | Scheduled Cases | Included Clean Cases | Excluded |
|---|---:|---:|---:|---:|
| `train` | 2010–2016 | 854 | 854 | 0 |
| `validation` | 2017 | 122 | 122 | 0 |
| `test` | 2018–2019 | 244 | 244 | 0 |
| **Total** | **2010–2019** | **1,220** | **1,220** | **0** |

- **Per-year counts:** Exactly `122` scheduled / `122` included / `0` excluded in every year `2010` through `2019` (including leap years `2012` and `2016`, `366` days in IMD annual files).
- **Quality & integrity checks (`scripts/validate_point_dataset_v1.py` → `PASS`):**
  - **Exclusions & missingness:** `0` missing IMD observations, `0` missing GEFS intervals, `0` invalid/negative values, `0` monotonicity violations (`0-6h < 0-3h`), `0` quantization clamps.
  - **Duplicates:** `0` duplicate `case_id`, `issue_time_utc`, or `valid_date_imd` entries (strictly 1 row per issue-date/valid-period case).
  - **Heavy rainfall preserved:** `37` cases with `observed_mm >= 100 mm` (max `226.3057 mm`) and `22` cases with `forecast_mm >= 100 mm` (max `209.0 mm`) retained without clipping.
  - **Existing 2019 smoke-case verification:** `2019-07-10T00:00:00Z` (`valid_date_imd = 2019-07-11`) appears **once**, lands in **`test`**, and reproduces `forecast_mm = 42.39 mm` vs `observed_mm = 43.455849 mm` (`abs_error_mm = 1.065849 mm`).
- **Value ranges across all 1,220 clean cases (`mm`):**

| Variable | Min | P25 | Median | Mean | P75 | P95 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| `forecast_mm` | 0.0000 | 10.7975 | 23.4200 | 27.8332 | 38.6975 | 68.1410 | 209.0000 |
| `observed_mm` | 0.0000 | 0.8516 | 6.5028 | 18.9404 | 24.3195 | 79.8076 | 226.3057 |
| `signed_error_mm` (`fcst - obs`) | -211.4057 | -1.2370 | +8.9058 | +8.8927 | +25.1223 | +51.3724 | +160.4501 |
| `abs_error_mm` | 0.0000 | 6.2319 | 17.0008 | 22.9125 | 30.8969 | 68.1705 | 211.4057 |

- **Storage & redistribution:** Raw files (`data/raw/`), processed CSVs (`data/processed/point_dataset_v1_2010_2019_26.5N_88.75E.csv` and `..._all.csv`), and the local model artifact (`model_artifacts/exploratory_lgbm_abs_error_v1.pkl`) are gitignored and kept local only (IMD non-commercial/attribution terms apply; cite Pai et al., 2014, *MAUSAM* 65(1), 1–18, and NOAA NODD). Only compact summary reports ([DATASET_V1_COVERAGE_REPORT.json](../data/DATASET_V1_COVERAGE_REPORT.json), [EXPLORATORY_MODEL_V1_REPORT.json](../data/EXPLORATORY_MODEL_V1_REPORT.json)) are tracked in Git.

---

## 3. Exploratory ML Regression (`abs_error_mm`)

> **Label:** `exploratory point-scale retrospective experiment; not operational skill`

- **Script:** `scripts/train_exploratory_abs_error_v1.py`
- **Environment & seed:** Python `3.14.7`, `lightgbm 4.7.0`, `scikit-learn 1.9.0`, `numpy 2.5.2`, `scipy 1.18.1`, `random_state = 42`.
- **Forecast-time (`t0`) features ONLY (verified leak-free):** `forecast_mm`, `fcst_0_3h_mm`, `fcst_3_6h_mm`, `fcst_6_12h_mm`, `fcst_12_18h_mm`, `fcst_18_24h_mm`, `fcst_24_27h_mm`, `valid_month`, `doy_sin`, `doy_cos`. Observed rainfall, signed error, absolute error, and future information are strictly excluded from features.
- **Model & selection:** `LGBMRegressor(objective="regression_l1", max_depth=3, num_leaves=7, min_child_samples=25, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, reg_alpha=1.0, reg_lambda=1.0, random_state=42)`. `n_estimators = 200` was chosen from `{25, 50, 75, 100, 150, 200}` using the `2017` validation split only; the `2018–2019` test split was not used for tuning.
- **Baselines (fitted on `train` 2010–2016 only):**
  1. Training-set global median `abs_error_mm`: `17.1697 mm`.
  2. Training-set month-specific median `abs_error_mm`: Jun `16.2768`, Jul `22.1100`, Aug `19.9800`, Sep `9.4957 mm`.

### Validation (`2017`, `n = 122`) and Untouched Test (`2018–2019`, `n = 244`) Results

| Model / Baseline | Val 2017 MAE (mm) | Test 2018–2019 (`n=244`) MAE (mm) | Test RMSE (mm) | Test Median Abs Residual (mm) |
|---|---:|---:|---:|---:|
| Baseline 1: Train Global Median (`17.1697 mm`) | 16.9982 | **16.8945** | 25.7554 | 12.8637 |
| Baseline 2: Train Month-Specific Median | 17.5371 | **16.8121** | 25.8708 | 11.6695 |
| Exploratory LightGBM L1 (`c00` + calendar) | 12.1855 | **9.6361** | 16.3927 | 4.2005 |

- **Test comparison:** LightGBM L1 achieved lower untouched test MAE than both train-only median baselines (`-7.2584 mm` vs global median, 95% bootstrap CI `[-8.9791, -5.6921] mm`; `-7.1760 mm` vs month median, 95% bootstrap CI `[-8.8292, -5.6287] mm`), with lower MAE in every monsoon month (`Jun: 8.21 vs 15.15`, `Jul: 12.20 vs 19.65`, `Aug: 8.82 vs 14.35`, `Sep: 9.25 vs 18.08 mm`).
- **Physical interpretation (critical caveat):** `forecast_mm` accounts for >60% of split gain (`6243.0`). Because precipitation errors are strongly heteroscedastic and GEFSv12 `c00` exhibits a substantial wet bias at this Himalayan foothill grid point (mean `signed_error_mm = +8.89 mm`), predicted rainfall magnitude alone strongly predicts error magnitude relative to a constant median. This does **not** constitute operational forecast-reliability skill.

---

## 4. Remaining Limitations & Open Governance Gates

1. **Single point, not Teesta basin average:** Results apply strictly to `26.5°N, 88.75°E`; spatial aggregation over an approved Teesta catchment polygon remains open.
2. **Single deterministic control member (`c00`):** No GEFSv12 ensemble members (`p01`–`p04`/`p10`), ensemble spread, or multi-model predictors were included.
3. **Reduced 10-year coverage (`2010–2019`):** Half of the full 20-year reforecast (`2000–2019`), yielding a 2-year (`n=244`) test period; inter-decadal monsoon variability is not fully sampled.
4. **No Gate 0 approval or operational classification:** Bust threshold, bust labels, `P(BUST)` calibration, abstention thresholds, and basin/product sign-off remain `OPEN`; the exploratory regressor is not wired into `backend/` or `frontend/`.
5. **IMD timestamp metadata:** IMD NetCDF-3 files encode midnight UTC stamps without `time_bounds`/`cell_methods`; 03:00 UTC alignment relies on official IMD/Pai et al. (2014) and GEE documentation.
