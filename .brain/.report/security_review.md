# Security Review

- **Status:** `COMPLETE_PENDING_REVIEW`
- **Owner:** Priyanshu (`feature/priyanshu-security-testing`)
- **Reviewer:** `TODO`
- **Date:** `2026-12-03`
- **Decision:** `CONDITIONAL_PASS_LOCAL_ONLY` (synthetic-replay local prototype verified; public deployment of `backend/app/` blocked by `AUTH-CTRL` `HIGH` finding and `C4`/`C5` open gates; pytest suites require `pydantic_settings` in active env).

## Scope & Files Reviewed

- **Governance & Contracts:** `README.md`, `.brain/PROJECT.brain.json`, `.brain/tools/validate_brain.py`, `.brain/SHA256SUMS.txt`, `.brain/.work/contracts/v1/*.json`, `Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_SECURITY_AUDIT.md`
- **Legacy Synthetic Replay Backend (`backend/castguard/`):** `config.py`, `errors.py`, `cases.py`, `scoring.py`, `responses.py`, `core.py`, `server.py`
- **FastAPI Serving Backend (`backend/app/`):** `main.py`, `core/config.py`, `core/logging.py`, `core/exceptions.py`, plus existing test coverage in `tests/api/test_security_boundaries.py`, `tests/api/test_error_handling.py`, `tests/api/test_reliability_score_api.py`, `backend/tests/test_app_health_and_security.py`, `backend/tests/test_logging_and_redaction.py`, `backend/tests/phase7/test_api_score_errors_and_openapi.py`, `backend/tests/phase8/test_phase8_replay_provenance_and_security.py`, `backend/tests/runtime/test_response_invariants.py`
- **Hygiene & Tests:** `.gitignore`, `.env.example`, `requirements.txt`, `tests/test_synthetic_replay_unittest.py`, `scripts/check_causality.py`

## Checks Performed

1. **Input validation:** Verified strict request/case/feature validation in `backend/castguard/` (28 unit/HTTP tests passing) and inspected Pydantic/repository validation (`extra="forbid"`, `^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$`) in `backend/app/`.
2. **API safety:** Verified no stack-trace leakage on HTTP 500, no secrets or payloads in `castguard.http` logs, no `eval`/`exec`/`pickle`, no user-controlled file paths, and no outbound network calls. Inspected `backend/app/` `debug=False`, `RedactingJsonFormatter`, `SensitiveDataFilter`, and `register_exception_handlers`.
3. **CORS:** Verified localhost-only defaults in both `backend/castguard/` and `backend/app/core/config.py` (wildcard `*` forbidden in `production`/`staging`; `Origin: null` blocked by default).
4. **Repository hygiene:** Verified zero tracked `.env`, `.pem`, `.key`, `secrets/`, or `__pycache__`/`*.pyc` files via `git ls-files`; `.env.example` holds placeholders only.
5. **Causality & invariants:** Verified `verification.value` rejected at `t0` and excluded from scoring, `advisory_only: true`, `state` in `{"TRUST", "CAUTION", "ABSTAIN"}`, and `p_bust: null` for `ABSTAIN` and `SYNTHETIC_REPLAY_ONLY`.

## Exact Commands & Results

- `python .brain/tools/validate_brain.py` → Exit `0` (`PASS`)
- `python scripts/check_causality.py` → Exit `0` (`PASS`)
- `python -m compileall -q backend scripts tests` → Exit `0`
- `python -m unittest tests.test_synthetic_replay_unittest -v` → Exit `0` (`Ran 28 tests — OK`)
- `1..20 | ForEach-Object { python -m unittest tests.test_synthetic_replay_unittest 2>&1 | Select-Object -Last 1 }` → `20/20 OK`
- `python -m unittest discover -s tests -p '*unittest.py' -v` → Exit `1` (`Ran 43 tests — FAILED (errors=1, skipped=1)`: `test_point_dataset_v1_unittest` failed to import missing `urllib3`; `test_point_scale_alignment_smoke_record` skipped)
- `python -m pytest tests/api -m isolated` → Exit `2`/collection error (`ModuleNotFoundError: No module named 'pydantic_settings'`)
- `python -m pytest backend/tests --ignore=backend/tests/phase8/test_phase8_readers_and_alignment.py` → `12 errors during collection` (`ModuleNotFoundError: No module named 'pydantic_settings'`)
- `python -m pytest tests/api -m live` → `NOT RUN` (backend cannot start without `pydantic_settings` in base Python 3.14.10 env)
- `.brain/SHA256SUMS.txt` check (`Windows-11-10.0.26340-SP0`, Python `3.14.10`, `core.autocrlf=true`) → `entries=114 missing=1 mismatches=26`

## Findings with Severity

- **`SEC-QA-003A` (HIGH — `backend/app/`, `AUTH-CTRL`):** `backend/app/` has no authentication or RBAC (cross-reference `Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_SECURITY_AUDIT.md`). **Public deployment blocked** until auth/RBAC is implemented.
- **`SEC-QA-003B` (Info — `backend/castguard/`):** Legacy `127.0.0.1` synthetic-replay-only prototype has no auth/rate-limiting; acceptable for local synthetic replay only.
- **`SEC-QA-001` (Medium):** `.brain/SHA256SUMS.txt` is stale (`entries=114 missing=1 mismatches=26` on Windows CRLF checkout; mismatch count varies by line endings, plus new files on this branch).
- **`SEC-QA-002` (Low):** `tests/` data/ML unittest modules and `backend/app/` pytest suites require `environment-data.yml` / backend dependencies; missing modules observed: `urllib3`, `pydantic_settings`.

## Limitations & Unresolved Risks

- Synthetic replay proves software-path behavior only; `model_training`, `live_ingestion`, and `production_deployment` remain `NOT_AUTHORIZED`.
- FastAPI (`backend/app/`) pytest suites and live API tests remain unexecuted in this base Python environment due to missing `pydantic_settings`.
- Full evidence report: [docs/SECURITY_QA_REPORT.md](../../docs/SECURITY_QA_REPORT.md).
