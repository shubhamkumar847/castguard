# CASTGUARD Phase 8 — Complete Backend Execution & Swagger Verification Report

**Workspace Root:** `D:\Jalpaiguri Hackathon`  
**Execution Date:** `2026-12-03`  
**Verification Mode:** Local FastAPI + Uvicorn Runtime Startup & Live HTTP API/OpenAPI Verification  
**Governance Boundaries Preserved:** `C1–C3` (`Option A` Approved), `C4` (`OPEN`), `C5` (`OPEN`), `P5-SPLIT-POLICY` (`PROPOSED`), `P5-LGBM-CFG` (`PROPOSED`), `P6-THRESHOLD-POLICY` (`PROPOSED`), `AUD-013` (`UNRESOLVED`), `AUTH-CTRL` (`ABSENT_NOT_IMPLEMENTED`).

---

## A. Environment

- **Python Version:** `Python 3.11.9` (`D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe`, backed by `C:\Users\RUPANJAN\AppData\Local\Programs\Python\Python311\python.exe`)
- **Virtual Environment Path:** [`D:\Jalpaiguri Hackathon\.venv`](file:///D:/Jalpaiguri%20Hackathon/.venv)
- **Dependency Installation Status:** Existing `.venv` verified usable without reinstalling; [`requirements.txt`](file:///D:/Jalpaiguri%20Hackathon/requirements.txt) holds `46/46` pinned packages, including `fastapi==0.165.0`, `uvicorn==0.55.0`, and `pydantic==2.14.4`.
- **`pip check` Result:** Exited `0` (`No broken requirements found.`).
- **Environment Templates & Secrets:** [`.env`](file:///D:/Jalpaiguri%20Hackathon/.env.example) is intentionally absent; [`.env.example`](file:///D:/Jalpaiguri%20Hackathon/.env.example) contains non-secret defaults (`CASTGUARD_APP_NAME=CASTGUARD`, `CASTGUARD_ENVIRONMENT=development`, `CASTGUARD_LOG_LEVEL=INFO`, `CASTGUARD_CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]`) and unpopulated placeholder `# CASTGUARD_NASA_EARTHDATA_TOKEN=__REPLACE_WITH_EARTHDATA_TOKEN__`.

## B. Application

- **Verified FastAPI Import Path:** [`backend.app.main:app`](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py) (`create_app()` factory; API title `CASTGUARD`, version `1.0.0`)
- **Uvicorn Startup Command:**
  ```powershell
  "D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
  ```
- **Port Used:** `127.0.0.1:8000` (verified free prior to startup; strictly bound to loopback `127.0.0.1`, not `0.0.0.0`)
- **Startup Result:** `SUCCESS` — Uvicorn reloader and ASGI server process initialized cleanly, registered CORS middleware, correlation/access logging middleware, global sanitized exception handlers ([`exceptions.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/exceptions.py)), and `v1` routers ([`routes/__init__.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/__init__.py)) with JSON startup log: `"Starting CASTGUARD backend foundation"` (`environment="development"`, `version="1.0.0"`).

## C. Swagger Documentation

- **Swagger UI (`http://127.0.0.1:8000/docs`):**
  - Live HTTP `GET /docs` returned **`200 OK`**.
  - Verified HTML `<title>CASTGUARD - Swagger UI</title>`, `SwaggerUIBundle` initialization pointing to `/openapi.json`, and verified CDN assets `https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js` (`200 OK`, `1,806,268` bytes) and `https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css` (`200 OK`, `205,828` bytes).
  - *Honest Verification Scope Note:* Automated Chrome DevTools DOM execution could not run in-browser because Chrome remote debugging (`DevToolsActivePort`) was unavailable on the host; interactive browser clicks were therefore not executed by headless Chrome, while all HTML, asset URLs, OpenAPI JSON, and live endpoints were verified via HTTP.
- **ReDoc (`http://127.0.0.1:8000/redoc`):**
  - Live HTTP `GET /redoc` returned **`200 OK`**.
  - Verified HTML `<title>CASTGUARD - ReDoc</title>`, `<redoc spec-url="/openapi.json"></redoc>`, and CDN bundle `https://cdn.jsdelivr.net/npm/redoc@2/bundles/redoc.standalone.js` (`200 OK`, `1,103,471` bytes).
- **OpenAPI JSON (`http://127.0.0.1:8000/openapi.json`):**
  - Live HTTP `GET /openapi.json` returned **`200 OK`** with valid JSON.
  - Confirmed metadata: `info.title = "CASTGUARD"`, `info.version = "1.0.0"`.
  - Confirmed routes (`4` API operations): `/api/v1/health`, `/api/v1/reliability/score`, `/api/v1/reliability/readiness`, `/api/v1/metadata/contract`.
  - Confirmed `8` component schemas: `CaseReplayScoreRequest`, `ContractMetadataResponse`, `ErrorDetail`, `ErrorResponse`, `HealthResponse`, `ReliabilityReadinessResponse`, `ReliabilityScoreRequest`, `ReliabilityScoreResponse`.
  - Confirmed `$ref` integrity: **`0` missing or broken `#/components/schemas/*` references**, and error status codes (`400`, `404`, `422`, `500`, `503`) mapped cleanly on `POST /api/v1/reliability/score`.

## D. API Route Inventory

| Method | Path | Description | Request Schema | Response Schema | Auth Requirement | Runtime Verification Status |
|---|---|---|---|---|---|---|
| `GET` | `/api/v1/health` | Backend service liveness check | None | `HealthResponse` (`500`, `503` -> `ErrorResponse`) | None (`AUTH-CTRL` absent) | `VERIFIED_HTTP_200` |
| `POST` | `/api/v1/reliability/score` | Evaluate causal forecast bust reliability (`TRUST` / `CAUTION` / fail-closed `ABSTAIN`) | `anyOf` [`CaseReplayScoreRequest`, `ReliabilityScoreRequest`] | `ReliabilityScoreResponse` (`400`, `404`, `422`, `500`, `503` -> `ErrorResponse`) | None (`AUTH-CTRL` absent) | `VERIFIED_HTTP_200` *(fail-closed `ABSTAIN`)* + `400`/`404`/`422` live + `503` isolated |
| `GET` | `/api/v1/reliability/readiness` | Component readiness, artifact loading & `C4`/`C5` gate telemetry | None | `ReliabilityReadinessResponse` | None (`AUTH-CTRL` absent) | `VERIFIED_HTTP_200` (`status="not_ready"`, `scoring_ready=false`) |
| `GET` | `/api/v1/metadata/contract` | Approved `C1–C3` (`Option A`), open `C4`/`C5`/`AUD-013`, and safety wording | None | `ContractMetadataResponse` | None (`AUTH-CTRL` absent) | `VERIFIED_HTTP_200` |
| `GET` | `/docs` | FastAPI Swagger UI documentation | None | HTML | None | `VERIFIED_HTTP_200` |
| `GET` | `/redoc` | FastAPI ReDoc documentation | None | HTML | None | `VERIFIED_HTTP_200` |
| `GET` | `/openapi.json` | Machine-readable OpenAPI 3.x specification | None | JSON (`OpenAPI`) | None | `VERIFIED_HTTP_200` |

## E. Health and Readiness

Distinct operational dimensions verified over live HTTP:

- **Application Running:** `YES` — Uvicorn serving `http://127.0.0.1:8000`.
- **API Process Health (`GET /api/v1/health` -> `200 OK`):** `status: "healthy"`, `service: "CASTGUARD"`, `version: "1.0.0"`, `environment: "development"`.
- **Dependency Status (`GET /api/v1/reliability/readiness` -> `200 OK`):**
  - `api`: `"healthy"`
  - `case_repository`: `"healthy"` (`registered_cases_count: 0` while `CASTGUARD_CASE_MANIFEST_PATH` is unset)
  - `model`: `"unavailable"` (`model_loaded: false`)
  - `calibrator`: `"unavailable"` (`calibration_loaded: false`)
  - `threshold_policy`: `"not_approved"` ([`threshold_policy_default.yaml`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/configs/threshold_policy_default.yaml) loaded with `approval_status: "PROPOSED"`)
- **Scoring Readiness:** **`false`** (`status: "not_ready"`, `service_status: "degraded_fail_closed_abstain"`, `fallback_mode: "FAIL_CLOSED_ABSTAIN"`, `reason: "Artifacts not configured (C4/C5 gates open)."`).
- **Production Readiness:** **`BLOCKED`** — Preserved `not_ready` / fail-closed `ABSTAIN` without forcing readiness to `true`; `c4_approved: false`, `c5_approved: false`, `AUTH-CTRL: ABSENT_NOT_IMPLEMENTED`.

## F. Reliability API Tests

### 1. Live HTTP Requests on `http://127.0.0.1:8000`

| Scenario | Payload / Request | Observed HTTP | Observed Body / Invariant Check |
|---|---|---|---|
| Valid inline causal request (`ReliabilityScoreRequest`) | `GEFSv12_reforecast`, `lead_day=3`, `lat=20.0`, `lon=78.0`, `c00..p04` | `200 OK` | `state="ABSTAIN"`, `abstained=true`, `p_bust=null`, `reason_codes=["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"]`, `X-Correlation-ID` echoed |
| Unknown case ID (`CaseReplayScoreRequest`) | `{"case_id": "CASE-UNKNOWN-999"}` | `404 Not Found` | `code="CASE_NOT_FOUND"`, sanitized message, correlation ID present |
| Missing `case_id` / empty body | `{}` | `422 Unprocessable Content` | `code="VALIDATION_ERROR"` |
| Malformed JSON | `{bad json` (`application/json`) | `400 Bad Request` | `code="MALFORMED_JSON"`, `details[0].code="json_invalid"` |
| Invalid extra field (`y_bust` label injection) | `{"case_id": "CASE-001", "y_bust": 1}` | `422 Unprocessable Content` | `code="VALIDATION_ERROR"` |
| Invalid case ID (path traversal) | `{"case_id": "../secret"}` | `422 Unprocessable Content` | `code="VALIDATION_ERROR"` |
| Unsupported lead day (`lead_day=12` inline) | `lead_day=12` | `422 Unprocessable Content` | `code="VALIDATION_ERROR"` |
| Unregistered route | `GET /api/v1/nonexistent` | `404 Not Found` | `code="HTTP_404"`, sanitized message |

### 2. Isolated Ephemeral Fixture Verification (`TestClient(create_app(...))`, leaving port 8000 untouched)

| Scenario | Test Condition | Observed HTTP | Observed Result & Invariants |
|---|---|---|---|
| Valid known synthetic test case (`CASE-SYNTH-001`) | Synthetic fixture bundle `bundle_v0_1_0_synth` + explicit synthetic test policy | `200 OK` | `state="TRUST"`, `label="No elevated bust signal"`, `abstained=false`, finite `p_bust=0.005579659225555501`, `is_synthetic_non_production=true` |
| Unsupported known case (`CASE-SYNTH-OOS`) | Repository case with `lead_day=12` (> `C2` max `9`) | `200 OK` | `state="ABSTAIN"`, `abstained=true`, `p_bust=null`, `reason_codes=["SCOPE_UNSUPPORTED_LEAD"]` |
| Missing model artifact | `TrustedModelLoader` / `ArtifactIntegrityOutcome(ARTIFACT_MISSING)` | `200 OK` | `state="ABSTAIN"`, `abstained=true`, `p_bust=null`, `reason_codes=["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"]` |
| Missing calibrator artifact (`calibrator.json` absent in bundle dir) | Copied synthetic bundle with `calibrator.json` removed | `200 OK` | `TrustedModelLoader` returns `ARTIFACT_MISSING` (`"Required bundle component 'calibrator.json' missing."`); API returns `ABSTAIN`, `abstained=true`, `p_bust=null`, `reason_codes=["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"]` |
| Repository unavailable | Simulated `case_repository_error` | `503 Service Unavailable` | `code="CASE_REPOSITORY_UNAVAILABLE"`, sanitized message without internal paths or stack trace |

All mandatory invariants verified: `ABSTAIN` enforces `abstained=true` and `p_bust=null`; `TRUST` enforces exact `"No elevated bust signal"` wording and safety disclaimer stating `P(BUST)` is **not** flood probability.

## G. Database and External Dependencies

- **Database Requirement:** **None required.** Static scan across `backend/**/*.py` for database drivers/ORMs (`pymongo`, `motor`, `sqlalchemy`, `psycopg`, `sqlite3`, `DATABASE_URL`, `MONGO_URI`) returned `0` matches.
- **Configured Optional Runtime Inputs (via env / `Settings` in [`config.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/config.py)):**
  - `CASTGUARD_THRESHOLD_POLICY_PATH`: Optional override YAML; defaults cleanly to [`threshold_policy_default.yaml`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/configs/threshold_policy_default.yaml) (`PROPOSED`).
  - `CASTGUARD_CASE_MANIFEST_PATH`: Optional SHA-256-verified JSON manifest for [`TrustedCaseRepository`](file:///D:/Jalpaiguri%20Hackathon/backend/app/repositories/case_repository.py); defaults cleanly to empty read-only repository (`0` cases).
  - `CASTGUARD_RUNTIME_BUNDLE_DIR`, `CASTGUARD_MODEL_ARTIFACT_PATH`, `CASTGUARD_CALIBRATION_ARTIFACT_PATH`: Optional model/calibrator artifact paths; unset by default (`C4`/`C5` open -> safe fail-closed `ABSTAIN`).
  - `CASTGUARD_NASA_EARTHDATA_TOKEN`: Optional secret placeholder, unset; never required for local API execution.

## H. Runtime Issues

- **Application Code Errors During Startup:** None. `backend.app.main:app` imported, booted, logged structured JSON requests with correlation IDs, and served all routes cleanly on first run without source edits.
- **Batch Script Reloader Process Discovery Detail (`STOP_BACKEND.bat`):** On Windows with `uvicorn ... --reload`, `.venv\Scripts\python.exe` spawns an intermediate base Python reloader process (holding port `8000` with matching `CommandLine`) plus a `multiprocessing.spawn` worker child. Updated [`STOP_BACKEND.bat`](file:///D:/Jalpaiguri%20Hackathon/STOP_BACKEND.bat) to filter only root matched PIDs (`backend.app.main:app` + `uvicorn` whose parent is not already matched) and stop via `taskkill /PID <pid> /T /F`, eliminating redundant child-PID warnings while leaving unrelated Python and port-8000 processes untouched; removed blocking `pause` from `STOP_BACKEND.bat`.
- **Browser Automation Unavailable:** Local Chrome remote debugging (`DevToolsActivePort`) was unavailable during verification, so interactive Chrome DOM inspection of `/docs` and `/redoc` did not execute; HTTP responses, HTML contents, CDN JS/CSS assets, OpenAPI `$ref` graph, and live endpoint payloads were verified directly via HTTP.
- **Isolated Synthetic Mock Detail Observed:** In an isolated synthetic test mock that passed an unrecognized reason literal `"CALIBRATION_MISSING"` directly (bypassing `TrustedModelLoader`), `RuntimeDecisionResponse` rejected the non-enum code and safely failed closed with `SYSTEM_UNEXPECTED_ERROR` (`ABSTAIN`, `abstained=true`, `p_bust=null`); testing an actual bundle missing `calibrator.json` via `TrustedModelLoader` produced the expected `["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"]`.
- **Remaining Non-Runtime Blockers:** `C4` (`OPEN`), `C5` (`OPEN`), `P5-SPLIT-POLICY` (`PROPOSED`), `P5-LGBM-CFG` (`PROPOSED`), `P6-THRESHOLD-POLICY` (`PROPOSED`), `AUD-013` (`UNRESOLVED`), `ADV-OOD` (`DEFERRED`), and `AUTH-CTRL` (`ABSENT_NOT_IMPLEMENTED`).

## I. Startup and Shutdown

### 1. Local Batch Scripts Created
- **Start Script:** [`START_BACKEND.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND.bat) — Changes to project root, activates `.venv`, runs `python -m pip check` and FastAPI/Uvicorn import checks, checks port `8000` without killing unrelated processes (reuses notice if CASTGUARD is already running, aborts with conflict diagnostic if another process owns port `8000`), displays all local/Swagger URLs, launches Uvicorn on `127.0.0.1:8000 --reload`, and pauses on error so the CMD window never silently closes.
- **Stop Script:** [`STOP_BACKEND.bat`](file:///D:/Jalpaiguri%20Hackathon/STOP_BACKEND.bat) — Queries `Win32_Process` via PowerShell for Python processes matching BOTH `uvicorn` and `backend.app.main:app`, terminates only the matched root process tree(s) with `taskkill /T /F`, leaves unrelated Python processes and non-matching port-8000 listeners untouched, and reports clear stop status. Verified live stop (`STOP_RC=0`, `PORT_8000_CLEAN`) and clean idle exit (`STOP_IDLE_RC=0`).

### 2. Safer Direct PowerShell Equivalents
```powershell
# Start cleanly in foreground (recommended in PowerShell)
Set-Location "D:\Jalpaiguri Hackathon"
& ".\.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Stop ONLY CASTGUARD Uvicorn process tree(s)
$procs = @(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" |
    Where-Object { $_.CommandLine -like '*uvicorn*' -and $_.CommandLine -like '*backend.app.main:app*' })
$ids = @($procs.ProcessId)
$procs | Where-Object { $ids -notcontains $_.ParentProcessId } |
    ForEach-Object { taskkill /PID $_.ProcessId /T /F }
```

## J. Final Status

| Verification Dimension | Status | Basis |
|---|---|---|
| **Backend Startup** | `RUNNING` (`PASS`) | Running locally via [`START_BACKEND.bat`](file:///D:/Jalpaiguri%20Hackathon/START_BACKEND.bat) -> Uvicorn on `http://127.0.0.1:8000` |
| **Swagger Availability** | `VERIFIED_HTTP` (`PASS`) | `GET /docs` returns `200 OK`; CDN assets `200 OK` *(headless Chrome DOM check unavailable: `DevToolsActivePort` absent)* |
| **OpenAPI Validity** | `VERIFIED` (`PASS`) | `GET /openapi.json` returns `200 OK`, title `CASTGUARD`, `4` routes, `8` schemas, `0` broken `$ref`s |
| **Route Registration** | `VERIFIED` (`PASS`) | All `4` v1 routes (`/health`, `/reliability/score`, `/reliability/readiness`, `/metadata/contract`) + docs routes active |
| **API Functional Verification** | `VERIFIED` (`PASS`) | Live HTTP (`200`, `400`, `404`, `422`) + isolated fixture verification (`TRUST` synthetic & `503` fail-closed) + full `pytest` regression (`149/149` pass) |
| **Dependency Readiness** | `VERIFIED` (`PASS`) | `.venv` Python `3.11.9`, `46/46` pinned packages, `pip check` exited `0`, no external DB required |
| **Model Readiness** | `UNAVAILABLE` (`BLOCKED` `C4`/`C5`) | Production bundle intentionally unconfigured; synthetic bundle blocked in `production` mode |
| **Scoring Readiness** | `NOT_READY` (`FAIL_CLOSED_ABSTAIN`) | `/api/v1/reliability/readiness` returns `status="not_ready"`, `scoring_ready=false`; `/score` safely returns `ABSTAIN` |
| **Production Readiness** | `BLOCKED` | `C4`, `C5`, `P5/P6` proposals, `AUD-013`, and `AUTH-CTRL` remain unresolved/absent |
