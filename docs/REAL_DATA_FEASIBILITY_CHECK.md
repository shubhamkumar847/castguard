# CASTGUARD Real-Data Feasibility Check & Provisional Point-Scale Smoke Test (2 Dec 2026)

> **Status:** `PROVISIONAL_POINT_SCALE_SMOKE_TEST_ONLY / BASIN_DATA_AND_MODEL_GATES_NOT_PASSED`
>
> **Provenance manifest:** [`data/PROVENANCE_MANIFEST.json`](../data/PROVENANCE_MANIFEST.json)
>
> **Unresolved Gate 0 Decisions:** Basin, exact forecast product/version, verification source, variable statistic, bust threshold, spatial support, evaluation split, and production scope remain `OPEN` pending team approval.

## 1. Scope & Forecast–Observation Pairing
- **Forecast compared:** **NOAA GEFSv12 retrospective reforecast control member `c00` total precipitation** (`APCP` / `tp`, `kg m^-2` = `mm`) — a single unperturbed control member, not an ensemble mean or spread metric.
- **Verification compared:** **IMD `0.25° × 0.25°` daily gridded rainfall** (`ind2019_rfp25.nc`, `RAINFALL`, `mm`).
- **Spatial support:** Nearest actual IMD `0.25°` grid cell (`26.5°N, 88.75°E`, nearest to `26.5°N, 88.7°E`), matched to GEFSv12 grid cell `26.5°N, 88.75°E`. **This is one provisional point-scale retrospective smoke test only — NOT a Teesta basin average, NOT a passed basin-data gate, and NOT model skill evidence.**

## 2. Downloaded Raw Artifacts (`data/raw/`, gitignored)

| Artifact | Source URL & HTTP Status | Size (bytes) | SHA-256 |
|---|---|---|---|
| `data/raw/imd/ind2019_rfp25.nc` | `POST https://www.imdpune.gov.in/cmpg/Griddata/RF25.php` (`RF25=2019`) → `HTTP/1.1 200 OK` | `25,431,832` | `c551c563b3514d492a2de94c706c1c254d5826656738b4a8e7dbd83841344a5b` |
| `data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2` | `GET https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast/2019/2019071000/c00/Days:1-10/apcp_sfc_2019071000_c00.grib2` → `HTTP/1.1 200 OK` | `28,169,736` | `d237fba3be2523c5542c8c6e3c9e1ae20646760f40091b3ce83f993699d98f9a` |
| `data/raw/gefsv12/2019071000/c00/apcp_sfc_2019071000_c00.grib2.idx` | `GET .../apcp_sfc_2019071000_c00.grib2.idx` → `HTTP/1.1 200 OK` | `5,962` | `00b104a81475152c27e8cf3b9819a2d7cee79929fd145248b67579eadae02aae` |

### Access Terms
- **NOAA GEFSv12 Reforecast (NODD):** Open to the public; attribution requested; no implied NOAA endorsement (`https://registry.opendata.aws/noaa-gefs-reforecast/`).
- **IMD Daily Gridded Rainfall (`0.25° × 0.25°`):** Cite Pai et al. (2014), *MAUSAM* 65(1), 1–18 (`https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html`); IMD warranty/liability disclaimer; GEE catalog (`https://developers.google.com/earth-engine/datasets/catalog/IMD_RAINFALL`) additionally notes non-commercial terms.

## 3. Environment, Windows Application Control, and Independent Decoder Cross-Check
- **Separate Windows environment (`.venv`, documented in `environment-data.yml`):** Blocked by Windows Application Control policy (`_netCDF4`, `_cffi_backend`, `unicodedata`, `grib_ls.exe` failed with `An Application Control policy has blocked this file`), as did pre-existing `env_eccodes` (`_multiarray_umath`). Windows Application Control was not bypassed.
- **IMD decoding:** Decoded in permitted `base` Python (`scipy.io.netcdf_file`, NetCDF-3 classic `CDF\x01`).
- **GEFSv12 decoding & independent standard cross-check:**
  - Custom pure-Python + NumPy WMO GRIB2 `DRT 5.3` decoder (`scripts/run_real_alignment_smoke.py`) was independently compared against **ECMWF `ecCodes 2.50.0` / `python-eccodes 2.50.0`** running in sanctioned WSL2 Ubuntu (`~/.venvs/eccodes`).
  - Across all 10 messages (`0-3h` through `24-30h`, `1,038,240` grid points each = `10,382,400` total values): **`max_abs_diff = 0.000e+00`** (`allclose` at `1e-12` = `True` on every message), and metadata (`shortName = "tp"`, `units = "kg m**-2"`, `dataDate = 20190710`, `dataTime = 0`, `perturbationNumber = 0`, `startStep`/`endStep`, `validityDate`/`validityTime`) matched exactly.

## 4. Verified IMD Date / Accumulation Convention & Decoded Metadata

### A. IMD `ind2019_rfp25.nc`
- **Global attributes:** `history = "FERRET V6.82   20-Feb-26"`, `Conventions = "CF-1.0"`.
- **Grid & missingness:** `LATITUDE` `6.5°N–38.5°N` (`129`), `LONGITUDE` `66.5°E–100.0°E` (`135`), `0.25°`; `missing_value = _FillValue = -999.0`; `units = "mm"`.
- **Date / accumulation convention:**
  - Inside `ind2019_rfp25.nc`, `TIME` uses `days since 1900-12-31 00:00:00` (`43291.0` → `2019-07-11T00:00:00Z`) and contains **no `time_bounds` or `cell_methods` attributes**.
  - External official documentation (`https://developers.google.com/earth-engine/datasets/catalog/IMD_RAINFALL` and IMD's standard daily rain-gauge observation day referenced in Pai et al., 2014) specifies that IMD daily date `YYYY-MM-DD` represents the **24-hour accumulation from `08:30 IST` (`03:00 UTC`) on `YYYY-MM-(DD-1)` to `08:30 IST` (`03:00 UTC`) on `YYYY-MM-DD`** (for `2019-07-11`: `2019-07-10T03:00:00Z` to `2019-07-11T03:00:00Z`).

### B. NOAA GEFSv12 `apcp_sfc_2019071000_c00.grib2`
- **Issue time:** `2019-07-10T00:00:00Z`, control member `c00` (`perturbationNumber = 0`, `tp` / `APCP`, `kg m^-2` = `mm`).
- **Grid:** `1440 × 721`, `90.0°N` to `-90.0°S`, `0.0°E` to `359.75°E`, `0.25° × 0.25°`, `scan_mode = 0`.
- **Decoded start/end steps (Messages 1–10):** `0-3h` (`D=2`), `0-6h` (`D=2`), `6-9h` (`D=2`), `6-12h` (`D=1`), `12-15h` (`D=2`), `12-18h` (`D=1`), `18-21h` (`D=2`), `18-24h` (`D=1`), `24-27h` (`D=2`), `24-30h` (`D=1`).
- **24-hour alignment arithmetic (`2019-07-10T03:00:00Z` to `2019-07-11T03:00:00Z`):** `(0-6h - 0-3h) + 6-12h + 12-18h + 18-24h + 24-27h`.

## 5. Provisional Point-Scale Smoke-Test Record & Opt-In Test
- **Point:** `26.5°N, 88.75°E` (`2019-07-10T03:00:00Z` to `2019-07-11T03:00:00Z`)
- **GEFS `c00` total precipitation:** `42.39 mm` (`10.83 + 4.8 + 9.5 + 13.5 + 3.76`)
- **IMD daily rainfall (`2019-07-11`):** `43.4558 mm`
- **Continuous error (`forecast - obs`):** `-1.0658 mm` (`abs_error = 1.0658 mm`)
- **`bust_label`:** `null` | **`p_bust`:** `null` | **`abstained`:** `true`
- **Test gating:** `tests/test_real_alignment_smoke_unittest.py` is opt-in (`CASTGUARD_RUN_REAL_DATA_TESTS=1`) and safely skips when gitignored `data/raw/` files are absent.
