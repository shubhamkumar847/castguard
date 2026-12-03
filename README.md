# CASTGUARD — Forecast Reliability Intelligence

> **Safety Boundary:** CASTGUARD estimates calibrated forecast-error reliability (`P(BUST)`) — whether an existing precipitation forecast (`GEFSv12_reforecast`) is expected to exceed a variable-specific error threshold. It does **not** generate weather forecasts, predict flood probability, or issue official flood warnings.

Project governance lives in [`.brain/`](.brain/) ([`PROJECT.brain.json`](.brain/PROJECT.brain.json)), coordinating parallel workstreams integrated into `main`.

See also:
- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) — implementation & gate status
- [`docs/DATASET_V1.md`](docs/DATASET_V1.md) & [`data/DATASET_V1_COVERAGE_REPORT.json`](data/DATASET_V1_COVERAGE_REPORT.json) — 2010–2019 point-scale coverage audit
- [`docs/REAL_DATA_FEASIBILITY_CHECK.md`](docs/REAL_DATA_FEASIBILITY_CHECK.md) & [`data/PROVENANCE_MANIFEST.json`](data/PROVENANCE_MANIFEST.json) — raw GEFSv12/IMD provenance & smoke alignment check
- [`START_BACKEND/README.md`](START_BACKEND/README.md), [`frontend/README.md`](frontend/README.md), & [`tests/api/README.md`](tests/api/README.md)

---

## System Architecture

### 1. End-to-End Platform & Governance Flow

```mermaid
flowchart TB
    subgraph L1["Layer 1: Data Sources & Offline Research Tracks (No Live Ingestion)"]
        GEFS["NOAA GEFSv12 Reforecast (00Z, c00 and p01-p04)"]
        IMD["IMD 0.25-deg Gridded Rainfall (indian_mainland, 4964 cells)"]
        V1V2["Offline Point V1 and 25-Sub-Basin V2 Pipelines"]
        SYNTH["Phase 5 Synthetic Validation Bundle (LightGBM + Isotonic, SHA-256)"]
        GEFS --> V1V2
        IMD --> V1V2
    end

    subgraph L2["Layer 2: Scientific Contracts & Causality Boundary"]
        CAUSAL["Causality Guard (feature_available_utc <= issue_time_utc)"]
        SCOPE["C1-C3 Scope Validator (GEFSv12, Leads 1-9, 03Z-03Z UTC)"]
        GATES["C4 BUST Threshold & C5 Data Access Gates (Status: OPEN)"]
        REPO["TrustedCaseRepository (Immutable Replay Cases, Zero Target Labels)"]
    end

    subgraph L3["Layer 3: FastAPI Serving & Fail-Closed Engine (Port 8000)"]
        FASTAPI["FastAPI App (health, readiness, metadata/contract, cases, score)"]
        ORCH["ReliabilityOrchestrator & RuntimeReliabilityEngine"]
        ABSTAIN_OUT["Fail-Closed Output: ABSTAIN (p_bust = null)"]
        FASTAPI --> ORCH
        ORCH --> ABSTAIN_OUT
    end

    subgraph L4["Layer 4: Sentinel Web Workstation (Port 3000)"]
        DASH["React + Vite Views (Dashboard, Case History, Provenance, Methodology, Dataset Status)"]
        KISHAN["Kishan Mode (?mode=kishan) with en / bn / hi / ne & Aa+ / High Contrast"]
        FASTAPI <--> DASH
        DASH <--> KISHAN
    end

    V1V2 -. "Offline Reports Only (integrated_into_synthetic_api: false)" .-> GATES
    SYNTH -. "Verified Synthetic Test Artifact (Disabled in Production Default)" .-> ORCH
    CAUSAL --> ORCH
    SCOPE --> ORCH
    GATES --> ORCH
    REPO --> ORCH
```

### 2. Request Validation & Fail-Closed Scoring Pipeline (`POST /api/v1/reliability/score`)

```mermaid
flowchart LR
    REQ["POST /api/v1/reliability/score (case_id or GEFSv12 payload)"] --> VALID{"Pydantic Schema & Safe case_id Check"}
    VALID -- "Malformed / Unknown / Bad Schema" --> ERR["HTTP 400 / 404 / 422 Sanitized ErrorResponse"]
    VALID -- "Valid" --> CAUSAL{"Causality & C1-C3 Scope Valid?"}
    CAUSAL -- "Future Leakage or Out-of-Scope" --> ABSTAIN["ABSTAIN (p_bust = null)"]
    CAUSAL -- "Pass" --> GATE{"C4/C5 Approved & Verified Model/Policy Loaded?"}
    GATE -- "C4/C5 OPEN or Artifact Unconfigured" --> ABSTAIN
    GATE -- "Approved Verified Bundle" --> THRESH{"Calibrated P(BUST) vs Policy Threshold"}
    THRESH -- "Below CAUTION Threshold" --> TRUST["TRUST: No elevated bust signal"]
    THRESH -- "At or Above CAUTION Threshold" --> CAUTION["CAUTION: ELEVATED BUST SIGNAL"]
```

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
- `GET /api/v1/health` — liveness check (`status: "healthy"`, public — no credentials required)
- `GET /api/v1/reliability/readiness` — `C4`/`C5` gate, artifact, and `FAIL_CLOSED_ABSTAIN` status (`reader` or `scorer`)
- `GET /api/v1/metadata/contract` — `C1`–`C3` Option A bounds, open gates, and `No elevated bust signal` label contract (`reader` or `scorer`)
- `GET /api/v1/metadata/data-ml-status` — Data/ML pipeline status (`reader` or `scorer`)
- `GET /api/v1/cases` — registered replay cases (`reader` or `scorer`)
- `POST /api/v1/reliability/score` — evaluates `case_id` replay or inline `GEFSv12_reforecast` payload (`scorer` only)
- `POST /api/v1/ml/area-error-v21`, `POST /api/v1/ml/synthetic-preview` — research/synthetic preview endpoints (`scorer` only)

### FastAPI Authentication & RBAC (`backend/app/`)
- Authentication is **ON by default** (`CASTGUARD_AUTH_ENABLED=true`). Missing or invalid credentials return `401 UNAUTHORIZED`; valid credentials lacking the required role return `403 FORBIDDEN`.
- Credentials are passed via `Authorization: Bearer <api_key>` or `X-API-Key: <api_key>`, hashed with SHA-256 and compared in constant time (`hmac.compare_digest`) against `CASTGUARD_API_KEY_HASHES`.
- Roles:
  - `reader`: read-only access to `/api/v1/reliability/readiness`, `/api/v1/cases`, `/api/v1/metadata/contract`, and `/api/v1/metadata/data-ml-status`.
  - `scorer`: full access to all `reader` endpoints plus `POST /api/v1/reliability/score`, `POST /api/v1/ml/area-error-v21`, and `POST /api/v1/ml/synthetic-preview`.
- Local development configuration:
  - Copy `.env.example` to `.env` and set `CASTGUARD_API_KEY_HASHES` (JSON `{"<64-hex-sha256>": "scorer"}` or comma-separated `reader:<sha256>,scorer:<sha256>`).
  - An explicit local-only bypass (`CASTGUARD_ALLOW_INSECURE_DEV_AUTH_BYPASS=true` or `CASTGUARD_AUTH_ENABLED=false`) is **off by default** and **forbidden** when `CASTGUARD_ENVIRONMENT` is `staging` or `production`.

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

# For the live suite, start the server with the test reader/scorer SHA-256 digests:
$env:CASTGUARD_API_KEY_HASHES = (python -c "import hashlib, json; h=lambda s: hashlib.sha256(s.encode()).hexdigest(); print(json.dumps({h('castguard-test-reader-key'):'reader', h('castguard-test-scorer-key'):'scorer'}))")
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
# In a second terminal:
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
