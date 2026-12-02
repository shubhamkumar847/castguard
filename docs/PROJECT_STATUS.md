# CASTGUARD Project Status

- **Last updated:** 2026-12-02
- **Overall status:** `FOUNDATION READY / MODEL NOT VERIFIED`
- **Current application mode:** `synthetic_replay_only` (deterministic rule-based demo)
- **Basin-data & model-validation gates:** `NOT_PASSED` (`PROVISIONAL_POINT_SCALE_SMOKE_TEST_ONLY`)

## 1. What Exists and Works Today

- **Runnable application (`backend/`, `frontend/`):** A Python standard-library HTTP API and static HTML page running a **synthetic rule-based replay** on one illustrative fixture (`demo-001` in `.brain/.testdata/v1/replay_case.json`, labelled `SYNTHETIC_REPLAY_ONLY`).
- **`p_bust` in synthetic mode:** **`p_bust` is `null` (`None`)** across all reliability states (`TRUST`, `CAUTION`, `ABSTAIN`). Deterministic rules route `state` and `reason_codes` to demonstrate the safety/abstention contract without inventing a probability.
- **One provisional point-scale alignment smoke test (`scripts/run_real_alignment_smoke.py`):** Compares **NOAA GEFSv12 `c00` total precipitation** (`APCP`/`tp`) with **IMD `0.25°` daily gridded rainfall** (`ind2019_rfp25.nc`) at nearest grid cell `26.5°N, 88.75°E` for `2019-07-10T03:00:00Z` to `2019-07-11T03:00:00Z` (`data/processed/real_alignment_smoke_20190710_c00.json`, tracked metadata in [`data/PROVENANCE_MANIFEST.json`](../data/PROVENANCE_MANIFEST.json)), with `bust_label = null` and `p_bust = null`. Custom GEFS GRIB2 decoding matched standard ECMWF `ecCodes 2.50.0` (WSL2 Ubuntu) with `max_abs_diff = 0.0` across all 10 messages. **This is one provisional point-scale smoke test only — not a Teesta basin average, not a passed basin-data or model-validation gate, and not skill evidence.**
- **Opt-in raw-data test (`tests/test_real_alignment_smoke_unittest.py`):** Requires `CASTGUARD_RUN_REAL_DATA_TESTS=1` and skips safely when gitignored `data/raw/` files are absent.
- **Model status:** **No real-data model has been trained, calibrated, or evaluated**, and **no real-data model skill has been evaluated**. Model training, live ingestion, and production deployment remain `NOT_AUTHORIZED`.
- **Governance & deliverables (`.brain/`, `deliverables/`):** JSON Schema v1 contracts, evaluation protocol, model specification, demo script, literature access audit, deterministic validator (`.brain/tools/validate_brain.py`), and 6-slide PPTX/PDF.

## 2. Advisory & Safety Boundary

CASTGUARD is a **forecast-reliability intelligence layer** intended to estimate whether an existing weather forecast may exceed an approved verification-error threshold (`P(BUST)`). It **does not** predict flood probability, generate weather or river-level forecasts, or issue official flood warnings.

## 3. Remaining Blockers

1. **Windows Application Control on `.venv` binaries:** Windows Application Control policy blocked `.venv` (`eccodes`, `cfgrib`, `netCDF4`, `grib_ls.exe`) and `env_eccodes` on the Windows host (independent `ecCodes 2.50.0` cross-check ran in WSL2 Ubuntu without bypassing Windows policy).
2. **Gate 0 open scientific decisions (`.brain/PROJECT.brain.json`):** Basin, exact forecast product/version, verification source, variable statistic, bust threshold, spatial support, chronological/event-holdout evaluation split, and production scope remain `OPEN`.
3. **Multi-member / basin-scale sample & `.git` history:** Only one member (`c00`), one date (`2019-07-11`), and one point (`26.5°N, 88.75°E`) have been smoke-tested, and this extracted workspace has no `.git` metadata.
