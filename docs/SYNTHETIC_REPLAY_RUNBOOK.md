# Synthetic Replay Runbook

This runbook covers the deterministic **synthetic replay** prototype for CASTGUARD.

> **Limitations:** This service runs a **deterministic synthetic rule-based replay** only. It does **not** prove real-world forecast skill, calibration quality, or production readiness, and it does **not** authorize live NWP ingestion or model training. In synthetic mode, `p_bust` is always `null` across `TRUST`, `CAUTION`, and `ABSTAIN` (not flood probability and not a trained-model probability), and `ABSTAIN` always sets `abstained: true`. All responses remain `advisory_only: true`. See `docs/PROJECT_STATUS.md` and `docs/REAL_DATA_FEASIBILITY_CHECK.md` (opt-in raw-data smoke tests require `CASTGUARD_RUN_REAL_DATA_TESTS=1`).

## 1. Validation and Replay Commands

From the repository root:

```bash
PYTHONPATH=backend python3 scripts/run_replay.py
python3 scripts/check_causality.py
python3 -m unittest discover -s tests -p '*unittest.py'
python3 .brain/tools/validate_brain.py
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH="backend"; python scripts/run_replay.py
python scripts/check_causality.py
python -m unittest discover -s tests -p '*unittest.py'
python .brain/tools/validate_brain.py
```

## 2. Starting the API Server and Frontend

Start the backend API server on port `8000`:

```bash
PYTHONPATH=backend python3 -m castguard
```

Default bind address and expected frontend API base URL: `http://127.0.0.1:8000`.

In a separate terminal, serve `frontend/index.html` through a local HTTP server (do not open via `file://`, because `Origin: null` and wildcard `*` are not allowed by default):

```bash
python3 -m http.server 3000 --directory frontend
```

Then open `http://localhost:3000` or `http://127.0.0.1:3000`.

### Environment Variables

- `CASTGUARD_PORT` (default `8000`): HTTP server port (`1`–`65535`).
- `CASTGUARD_CASES_PATH` (default `.brain/.testdata/v1/replay_case.json`): Case JSON file, list of cases, or directory of `.json` case files.
- `CASTGUARD_FEATURE_SCHEMA_VERSION` (default `1.0`): Expected value when `expected_feature_schema_version` is provided in score requests.
- `CASTGUARD_ALLOWED_ORIGIN` (default `http://localhost:3000,http://127.0.0.1:3000`): Comma-separated list of exact CORS allowed origins.

## 3. Endpoints and Manual Checks

### Health Check

```bash
curl -s http://127.0.0.1:8000/api/v1/health
```

Expected response:

```json
{"status": "ok", "mode": "synthetic_replay_only", "model_training": "NOT_AUTHORIZED", "live_ingestion": "NOT_AUTHORIZED"}
```

### List Cases

```bash
curl -s http://127.0.0.1:8000/api/v1/cases
```

Expected response:

```json
{"cases": ["demo-001"]}
```

### Score Case

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/reliability/score \
  -H "Content-Type: application/json" \
  -d '{"case_id":"demo-001"}'
```

Optional field: `"expected_feature_schema_version": "1.0"`.

### Error Codes

All error responses return `{"error": "<ERROR_CODE>", "message": "<details>"}`:

- `400 INVALID_JSON`: Malformed JSON body.
- `400 INVALID_REQUEST_BODY`: JSON body is not an object.
- `400 UNEXPECTED_REQUEST_FIELDS`: Unknown fields in request body.
- `400 CASE_ID_REQUIRED`: Missing, non-string, or empty `case_id`.
- `400 INVALID_FEATURE_SCHEMA_VERSION`: Non-string or empty `expected_feature_schema_version`.
- `400 UNSUPPORTED_FEATURE_SCHEMA_VERSION`: Mismatched `expected_feature_schema_version`.
- `400 INVALID_CONTENT_LENGTH`: Invalid `Content-Length` header.
- `404 UNKNOWN_CASE_ID`: Requested `case_id` not found.
- `404 NOT_FOUND`: Unknown endpoint path.
- `500 INTERNAL_ERROR`: Unexpected server error (no stack traces leaked).
