# CASTGUARD — Forecast Reliability Intelligence

> **Safety Boundary:** CASTGUARD estimates calibrated forecast-error reliability (`P(BUST)`) — whether an existing precipitation forecast (`GEFSv12_reforecast`) is expected to exceed a variable-specific error threshold. It does **not** generate weather forecasts, predict flood probability, or issue official flood warnings.

Project governance lives in [`.brain/`](.brain/) ([`PROJECT.brain.json`](.brain/PROJECT.brain.json)), coordinating parallel workstreams integrated into `main`.

See also:
- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) — implementation & gate status
- [`docs/DATASET_V1.md`](docs/DATASET_V1.md) & [`data/DATASET_V1_COVERAGE_REPORT.json`](data/DATASET_V1_COVERAGE_REPORT.json) — 2010–2019 point-scale coverage audit
- [`docs/REAL_DATA_FEASIBILITY_CHECK.md`](docs/REAL_DATA_FEASIBILITY_CHECK.md) & [`data/PROVENANCE_MANIFEST.json`](data/PROVENANCE_MANIFEST.json) — raw GEFSv12/IMD provenance & smoke alignment check
- [`START_BACKEND/README.md`](START_BACKEND/README.md), [`frontend/README.md`](frontend/README.md), & [`tests/api/README.md`](tests/api/README.md)

---

## Current Integration & Governance Status

- **Backend API (`backend/app/main.py`):** FastAPI service exposing health, contract metadata, readiness telemetry, replay case listing, and reliability scoring. While `C4` (BUST threshold `tau_mm` & formula) and `C5` (multi-year IMD data approval) remain `OPEN`, live scoring runs **fail-closed** (`model_loaded: false`, `calibration_loaded: false`) and returns **`ABSTAIN` (`p_bust: null`)**. Legacy `.brain` replay compatibility is preserved under `backend/castguard/`.
- **Frontend UI (`frontend/`):** React + TypeScript + Vite workstation featuring 5 views (`Dashboard`, `Case History`, `Provenance`, `Methodology & Scope`, `Dataset Status`), **Kishan Mode** (`?mode=kishan`), `en`/`bn`/`hi`/`ne` i18n, and `Aa+` / High Contrast controls wired to the FastAPI backend via CORS.
- **ML & Data Layers (`data/`, `scripts/`):**
  - **Exploratory real-data pipeline (offline only):** [`data/EXPLORATORY_MODEL_V1_REPORT.json`](data/EXPLORATORY_MODEL_V1_REPORT.json) and the `area-dataset-v2` scripts (`scripts/build_area_dataset_v2.py`, `scripts/decode_gefsv12_areas_eccodes.py`, `scripts/validate_area_dataset_v2.py`, `scripts/train_exploratory_area_v2.py`) remain offline research tracks (`integrated_into_synthetic_api: false`, raw/processed artifacts gitignored).
  - **Phase 5 synthetic bundle:** Verified LightGBM + Isotonic calibration test bundle at `data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth/` passes integrity checks in isolated/runtime tests and is disabled in default fail-closed serving.
- **Authorizations (`.brain/PROJECT.brain.json`):** `model_training`, `live_ingestion`, and `production_deployment` remain `NOT_AUTHORIZED`.

---

## Running Locally

### 1. Backend (`http://127.0.0.1:8000`)
Windows one-click launcher:
```bat
START_BACKEND.bat
```
Or run directly from the repo root (`castguard/`):
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Stop launcher-managed process with `STOP_BACKEND.bat`.

### 2. Frontend (`http://localhost:3000`)
From `castguard/frontend/`:
```powershell
npm install
npm run dev -- --port 3000
```
*(Production build/preview runs via `npm run build` and `npm run preview -- --port 3000 --host 127.0.0.1`.)*

### Key API Endpoints (`/api/v1`)
- `GET /api/v1/health` — liveness check (`status: "healthy"`)
- `GET /api/v1/reliability/readiness` — `C4`/`C5` gate, artifact, and `FAIL_CLOSED_ABSTAIN` status
- `GET /api/v1/metadata/contract` — `C1`–`C3` Option A bounds, open gates, and `No elevated bust signal` label contract
- `GET /api/v1/cases` — registered replay cases (defaults to `CASE-TEESTA-DEMO-001`)
- `POST /api/v1/reliability/score` — evaluates `case_id` replay or inline `GEFSv12_reforecast` payload (`TRUST` / `CAUTION` / `ABSTAIN`)

---

## Verification & Tests

Run from `castguard/`:

```powershell
# Governance & causality checks
python .brain/tools/validate_brain.py
python scripts/check_causality.py

# Baseline synthetic replay CLI & unit tests
python scripts/run_replay.py
python -m unittest tests/test_synthetic_replay_unittest.py

# Area Dataset v2 & Backend suites
python -m pytest tests/test_area_dataset_v2_unittest.py backend/tests --ignore=backend/tests/phase8/test_phase8_readers_and_alignment.py

# API contract suites (isolated + live against running :8000 server)
python -m pytest tests/api -m isolated
python -m pytest tests/api -m live

# Frontend unit tests & production build
npm --prefix frontend test
npm --prefix frontend run build
```

*(Note: `backend/tests/phase8/test_phase8_readers_and_alignment.py` requires `eccodes`.)*

---

## Repository Layout

- `.brain/` — governance specs, schemas, synthetic fixture, and validation tools
- `backend/` — FastAPI application (`app/`), ML/calibration pipelines (`pipelines/`, `model_training/`, `runtime/`, `phase4_features/`, `phase4_target/`), and baseline replay compat (`castguard/`)
- `frontend/` — React + TypeScript + Vite web application
- `data/` — coverage, provenance, and exploratory reports plus Phase 5 synthetic validation artifacts
- `scripts/` — causality/replay checks and `area-dataset-v2` pipeline scripts
- `tests/` — API contract suite (`tests/api/`), `area-dataset-v2` unit tests, and synthetic replay tests
- `deliverables/` — final presentation (`PPTX` / `PDF`) and submission documentation
