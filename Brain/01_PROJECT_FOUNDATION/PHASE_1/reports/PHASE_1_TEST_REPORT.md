# CASTGUARD — Phase 1 Test Report

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Scope:** Phase 1 Backend Foundation (`20` tests) + Phase 0 Regression Suite (`23` tests) + Live Uvicorn Verification + Environment Integrity Checks  
**Python Runtime:** `Python 3.11.9` (`D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe`)  
**Date:** `2026-12-02`

---

## 1. Executive Summary

- **Combined Automated Suite:** `43 passed, 0 failed, 0 skipped` (`25.30s` pytest execution; `rc=0`; `1` upstream `StarletteDeprecationWarning`).
- **Dependency Consistency (`pip check`):** `rc=0` — `No broken requirements found.`
- **Live ASGI Server Verification:** `uvicorn backend.app.main:app --host 127.0.0.1 --port 62897` returned `HTTP 200` on `/api/v1/health`, `/docs`, and `/openapi.json` (`httpx.Client(trust_env=False)`).
- **Git Security Check:** `git status --short` (`rc=0`, `18` entries) showed zero `.env`, raw/processed `.grib2`/`.nc`/`.idx` datasets, or `backups/` files tracked or untracked.

---

## 2. Phase 1 Automated Test Suite Breakdown (`20/20` Passed)

### 2.1 Configuration Validation ([test_config.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_config.py)) — `10/10` Passed

- `test_default_settings_load_cleanly_without_env_file` — Verified clean defaults (`CASTGUARD`, `1.0.0`, `development`, `debug=False`, `/api/v1`) and redacted `safe_summary()` with `has_earthdata_credentials=False`.
- `test_settings_load_from_dotenv_file_and_comma_cors` — Verified `.env` parsing, uppercase `log_level` normalization, comma-separated `CASTGUARD_CORS_ORIGINS`, `SecretStr` protection, and `"[REDACTED]"` masking in `safe_summary()`.
- `test_invalid_configuration_rejected_cleanly[kwargs0..7]` (`8` cases) — Verified `ValidationError` rejection for wildcard CORS in `production`/`staging`, `debug=True` in `production`, invalid `log_level`, invalid `environment`, missing leading `/` on `api_v1_prefix`, trailing `/` on `api_v1_prefix`, and non-HTTP CORS scheme (`ftp://bad.example.com`).

### 2.2 Logging & Secret Redaction ([test_logging_and_redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_logging_and_redaction.py)) — `4/4` Passed

- `test_redact_text_and_mapping_mask_sensitive_credentials` — Verified bearer header masking, inline key-value masking, boolean non-redaction, and nested dict secret key redaction.
- `test_structured_json_logging_includes_context_correlation_and_redacts_exceptions` — Verified JSON log structure (`timestamp_utc`, `level`, `logger`, `correlation_id`, `context`, `exception`) and inline token redaction inside logged exceptions.
- `test_configure_logging_level_switching_and_handler_dedup` — Verified repeated `configure_logging()` calls do not duplicate stream handlers while updating log levels dynamically.
- `test_sanitize_correlation_id` — Verified valid client correlation IDs pass through cleanly while malformed/newline-containing values fall back to fresh hex UUIDs.

### 2.3 Foundational Schemas ([test_schemas.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_schemas.py)) — `2/2` Passed

- `test_health_response_valid_and_rejects_extra_fields` — Verified `HealthResponse` UTC timestamp factory and `extra="forbid"`.
- `test_error_response_and_api_response_validation` — Verified `ErrorResponse` and `ApiResponse[HealthResponse]` validation and strict `extra="forbid"`.

### 2.4 FastAPI App, Security & Health Endpoint ([test_app_health_and_security.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_app_health_and_security.py)) — `4/4` Passed

- `test_default_app_import_lifespan_openapi_and_health` — Verified default `backend.app.main.app`, lifespan context execution, `/openapi.json` path registration, and `/api/v1/health` `200 OK` + `X-Correlation-ID` echo.
- `test_health_service_failure_and_degraded_return_503_error_schema` — Verified `503` `ErrorResponse` envelope on both exception-raising health provider and `"degraded"` status.
- `test_standard_error_responses_404_422_and_safe_500` — Verified `404` (`HTTP_404`), `422` (`VALIDATION_ERROR`), and `500` (`INTERNAL_SERVER_ERROR`) never leak secrets or stack traces in JSON responses while preserving `X-Correlation-ID`.
- `test_cors_allows_configured_origin_and_blocks_disallowed_origin` — Verified allowed origin receives `Access-Control-Allow-Origin` and disallowed origin does not.

---

## 3. Preserved Phase 0 Regression Suite Breakdown (`23/23` Passed)

- [test_phase0_inspection.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_inspection.py) — `7/7` Passed
- [test_phase0_matched_samples.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_matched_samples.py) — `2/2` Passed
- [test_phase0_spatial_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_spatial_alignment.py) — `6/6` Passed
- [test_phase0_time_alignment.py](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_phase0_time_alignment.py) — `8/8` Passed

---

## 4. Live Uvicorn Runtime Evidence

Observed response from live `uvicorn backend.app.main:app --host 127.0.0.1 --port 62897`:
- `GET /api/v1/health` -> `HTTP 200`, `X-Correlation-ID: 2e49b697dedf4282a877317273226eae`
  - Payload: `{"status": "healthy", "service": "CASTGUARD", "version": "1.0.0", "environment": "development", "timestamp_utc": "2026-12-02T11:24:08.499050Z"}`
- `GET /docs` -> `HTTP 200`
- `GET /openapi.json` -> `HTTP 200` (`paths: ["/api/v1/health"]`)

---

## 5. Known Warnings / Environment Notes

- **Upstream Warning (`1`):** `starlette.testclient` (`starlette==1.10.0`) warns `Using httpx with starlette.testclient is deprecated; install httpx2 instead.` This is an upstream Starlette/FastAPI testclient notice and caused zero failures.
- **Host Proxy Note:** Local TCP verification against `127.0.0.1` required `httpx.Client(trust_env=False)` so host proxy variables do not intercept loopback HTTP requests.
