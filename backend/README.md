# CASTGUARD Backend (Synthetic Replay Only)

Deterministic Forecast Reliability Intelligence API for synthetic replay fixtures.

> **Important:** This backend is a **synthetic rule-based replay only**. It does **not** generate weather forecasts, issue official warnings, ingest live NWP data, train models, or prove real-world forecast skill. All outputs are `advisory_only: true`, and `p_bust` is `null` in synthetic mode (no trained model exists and `P(BUST)` is not flood probability).

## Architecture

- `castguard/config.py`: Environment-variable configuration (`CastguardConfig`, `load_config`).
- `castguard/errors.py`: Structured exception types with stable error codes.
- `castguard/cases.py`: Case loading and strict `t0` schema/causality validation (`load_case`, `load_cases`, `validate_case`).
- `castguard/scoring.py`: Deterministic reliability decision logic (`evaluate_reliability`). Never reads verification data.
- `castguard/responses.py`: Response and error payload builders (`build_reliability_response`, `build_health_response`, `build_cases_response`, `build_error_response`).
- `castguard/core.py`: Facade preserving `load_case` and `score_case`.
- `castguard/server.py`: Standard-library `ThreadingHTTPServer` transport, request validation, safe CORS, and minimal structured request logging.

## Starting the Server

```bash
PYTHONPATH=backend python3 -m castguard
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH="backend"; python -m castguard
```

The backend listens on `http://127.0.0.1:8000` by default.

## Frontend Local Development

`frontend/index.html` calls the backend at API base URL `http://127.0.0.1:8000` (`POST http://127.0.0.1:8000/api/v1/reliability/score`). Serve it through a local HTTP server in a separate terminal rather than opening it via `file://` (`Origin: null` and wildcard `*` are not allowed by default):

```bash
python3 -m http.server 3000 --directory frontend
```

Then open `http://localhost:3000` or `http://127.0.0.1:3000` while the backend runs on port `8000`. To allow additional local dev origins, set `CASTGUARD_ALLOWED_ORIGIN` as a comma-separated list of exact origins (for example, `http://localhost:3000,http://127.0.0.1:3000`).

## Running the Replay and Tests

```bash
PYTHONPATH=backend python3 scripts/run_replay.py
python3 scripts/check_causality.py
python3 -m unittest discover -s tests -p '*unittest.py'
python3 .brain/tools/validate_brain.py
```

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `CASTGUARD_PORT` | `8000` | TCP port on `127.0.0.1` (`1`–`65535`). |
| `CASTGUARD_CASES_PATH` | `.brain/.testdata/v1/replay_case.json` | Path to a case JSON file, list of cases, or directory of `.json` case files. |
| `CASTGUARD_FEATURE_SCHEMA_VERSION` | `1.0` | Supported `expected_feature_schema_version` value. |
| `CASTGUARD_ALLOWED_ORIGIN` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated origins allowed for CORS. Set empty to disable CORS headers. |

## API Endpoints

### `GET /api/v1/health`

Response (`200`):

```json
{
  "status": "ok",
  "mode": "synthetic_replay_only",
  "model_training": "NOT_AUTHORIZED",
  "live_ingestion": "NOT_AUTHORIZED"
}
```

### `GET /api/v1/cases`

Response (`200`, deterministic sorted order):

```json
{
  "cases": ["demo-001"]
}
```

### `POST /api/v1/reliability/score`

Request:

```json
{
  "case_id": "demo-001",
  "expected_feature_schema_version": "1.0"
}
```

`expected_feature_schema_version` is optional.

Response (`200`):

```json
{
  "prediction_id": "replay:demo-001",
  "case_id": "demo-001",
  "issue_time": "2026-01-10T00:00:00Z",
  "valid_time": "2026-01-11T00:00:00Z",
  "variable": "temperature",
  "location": {
    "lat": 26.5,
    "lon": 88.7
  },
  "state": "CAUTION",
  "p_bust": null,
  "abstained": false,
  "advisory_only": true,
  "evidence": [
    {
      "type": "synthetic_replay_feature",
      "fixture_type": "SYNTHETIC_REPLAY_ONLY",
      "features": {
        "ensemble_spread": 1.8,
        "model_disagreement": 2.1,
        "source_complete": true,
        "ood_score": 0.12
      }
    }
  ],
  "provenance": [
    {
      "source": "synthetic_fixture",
      "case_id": "demo-001",
      "model": "deterministic_safety_demo",
      "model_status": "NOT_A_TRAINED_MODEL",
      "note": "Deterministic synthetic rule-based replay demo; p_bust is null (no trained model)."
    }
  ],
  "reason_codes": ["ELEVATED_DISAGREEMENT"]
}
```

In synthetic mode (`SYNTHETIC_REPLAY_ONLY`), `p_bust` is always `null` across `TRUST`, `CAUTION`, and `ABSTAIN`. When `state` is `ABSTAIN`, `abstained` is `true` and `p_bust` is `null`.

## Error Codes

Errors use a consistent JSON structure:

```json
{
  "error": "ERROR_CODE",
  "message": "human-readable explanation"
}
```

| HTTP Status | Error Code | Meaning |
| --- | --- | --- |
| `400` | `INVALID_JSON` | Malformed UTF-8 or JSON request body. |
| `400` | `INVALID_REQUEST_BODY` | JSON body is not an object. |
| `400` | `UNEXPECTED_REQUEST_FIELDS` | Request contains unsupported keys. |
| `400` | `CASE_ID_REQUIRED` | `case_id` is missing, non-string, or empty. |
| `400` | `INVALID_FEATURE_SCHEMA_VERSION` | `expected_feature_schema_version` is non-string or empty. |
| `400` | `UNSUPPORTED_FEATURE_SCHEMA_VERSION` | `expected_feature_schema_version` does not match `CASTGUARD_FEATURE_SCHEMA_VERSION`. |
| `400` | `INVALID_CONTENT_LENGTH` | `Content-Length` header is invalid or negative. |
| `404` | `UNKNOWN_CASE_ID` | `case_id` is not in the loaded replay cases. |
| `404` | `NOT_FOUND` | Unknown endpoint path. |
| `500` | `INTERNAL_ERROR` | Unexpected internal error (stack traces are never returned). |
