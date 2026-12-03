# CASTGUARD Automated API Test Suite (`tests/api/`)

Comprehensive automated functional, negative, OpenAPI contract, error-handling, and security-boundary verification suite for CASTGUARD's FastAPI backend (`backend.app.main:app`).

---

## Structure

- [`conftest.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/conftest.py) — Custom `live` (Mode A) and `isolated` (Mode B) pytest markers, `--api-base-url` option (default `http://127.0.0.1:8000`), live `httpx` client (`trust_env=False`, never falls back to mocks), isolated `TestClient` factory, and shared scientific/security invariant validators.
- [`test_health_api.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_health_api.py) — Tests `GET /api/v1/health` (HTTP 200, UTC ISO timestamp, HTTP 405 on unsupported methods, isolated 503 failure simulation).
- [`test_readiness_api.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_readiness_api.py) — Tests `GET /api/v1/reliability/readiness` (all 19 fields, fail-closed gating when `C4`/`C5`/artifacts/policy unapproved, dynamic state transition in isolated synthetic mode).
- [`test_metadata_api.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_metadata_api.py) — Tests `GET /api/v1/metadata/contract` (`C1`–`C3` `Option A`, `4,964` approved cells != `129×135`, `C4`/`C5` `OPEN`, `AUD-013` `UNRESOLVED`, Brain cross-check).
- [`test_reliability_score_api.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_reliability_score_api.py) — Tests `POST /api/v1/reliability/score` (unknown case `404`, invalid case ID `422`, missing `case_id` `422`, wrong schema version `422`/`404`/`ABSTAIN`, malformed JSON `400`, empty body `422`, missing model/calibrator `ABSTAIN`, synthetic replay, `TRUST`/`CAUTION`/`ABSTAIN` and `NaN`/Inf invariants).
- [`test_cases_api.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_cases_api.py) — Tests `GET /api/v1/cases` (`200` case list, `405` on unsupported `POST`, repository vs default `CASE-TEESTA-DEMO-001` fallback) and live `CASE-TEESTA-DEMO-001` fail-closed replay.
- [`test_openapi_contract.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_openapi_contract.py) — Tests `/openapi.json`, `/docs`, `/redoc` availability, all `5` registered API paths, `$ref` integrity, status codes, and audits OpenAPI examples/defaults and label casing for contradictions.
- [`test_error_handling.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_error_handling.py) — Tests `400 MALFORMED_JSON`, `404 CASE_NOT_FOUND`, `422 VALIDATION_ERROR`, isolated `503 CASE_REPOSITORY_UNAVAILABLE`, isolated `503 ARTIFACT_DEPENDENCY_UNAVAILABLE`, and isolated `500 INTERNAL_SERVER_ERROR` without path/traceback/secret leakage.
- [`test_security_boundaries.py`](file:///D:/Jalpaiguri%20Hackathon/tests/api/test_security_boundaries.py) — Verifies zero hardcoded secrets/restricted IDs, `y_bust`/`obs_imd_mm` isolation, path traversal rejection, and local CORS boundaries.

---

## Execution Modes (Strictly Separated)

### One-Click Runner (Generates Logs & Markdown Report)
Double-click [`scripts/RUN_API_TESTS.bat`](file:///D:/Jalpaiguri%20Hackathon/scripts/RUN_API_TESTS.bat) or run from PowerShell:
```powershell
cmd /c ".\scripts\RUN_API_TESTS.bat"
```
This runs Mode A and Mode B separately, saves JUnit XML and console logs under `reports/api_tests/`, and generates [`reports/api_tests/latest_api_test_report.md`](file:///D:/Jalpaiguri%20Hackathon/reports/api_tests/latest_api_test_report.md).

### Direct Pytest Commands
```powershell
# Mode A — Live HTTP against http://127.0.0.1:8000 (fails explicitly if server is down)
& ".\.venv\Scripts\python.exe" -m pytest tests/api -m live -v

# Mode B — Isolated FastAPI TestClient & dependency overrides (no external server required)
& ".\.venv\Scripts\python.exe" -m pytest tests/api -m isolated -v
```
