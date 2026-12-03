# Security Review

- **Status:** `COMPLETE_PENDING_REVIEW`
- **Owner:** Priyanshu (`feature/priyanshu-security-testing`)
- **Base Commit:** `e1c9edf` (`origin/main`, merged cleanly with `11f0ce5`)
- **Reviewer:** `TODO`
- **Date:** `2026-12-03`
- **Decision:** `CONDITIONAL_PASS_LOCAL_ONLY` (both the stdlib synthetic replay suite and the FastAPI `isolated`, `backend/tests`, and `live` suites are verified and passing in `.venv`; public deployment of `backend/app/` remains blocked by `AUTH-CTRL` `HIGH` finding and `C4`/`C5` open gates).

## Scope & Files Reviewed

- **Governance & Contracts:** `README.md`, `.brain/PROJECT.brain.json`, `.brain/tools/validate_brain.py`, `.brain/SHA256SUMS.txt`, `.brain/.work/contracts/v1/*.json`, `Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_SECURITY_AUDIT.md`
- **Legacy Synthetic Replay Backend (`backend/castguard/`):** `config.py`, `errors.py`, `cases.py`, `scoring.py`, `responses.py`, `core.py`, `server.py`
- **FastAPI Serving Backend (`backend/app/`):** `main.py`, `core/config.py`, `core/logging.py`, `core/exceptions.py`, plus `tests/api/` and `backend/tests/`
- **Portability Inspection:** `data/reports/phase5_synthetic_validation/registry.json`, `backend/model_training/versioning.py`
- **Hygiene & Tests:** `.gitignore`, `.env.example`, `requirements.txt`, `tests/test_synthetic_replay_unittest.py`, `scripts/check_causality.py`

## Exact Commands & Results

- `python .brain/tools/validate_brain.py` → Exit `0` (`PASS`)
- `python scripts/check_causality.py` → Exit `0` (`PASS`)
- `python -m compileall -q backend scripts tests` → Exit `0`
- `python -m unittest tests.test_synthetic_replay_unittest -v` → Exit `0` (`28/28 OK`)
- 100x repeat of `tests.test_synthetic_replay_unittest` → **`100/100 PASS`** (`0` failures)
- `.\.venv\Scripts\python.exe -m pytest tests/api -m isolated -q` → Exit `0` (`13 passed, 30 deselected, 1 warning in 0.76s`)
- `.\.venv\Scripts\python.exe -m pytest backend/tests --ignore=backend/tests/phase8/test_phase8_readers_and_alignment.py -q` → Exit `0` (`106 passed, 1 warning in 11.62s`)
- `.\.venv\Scripts\python.exe -m pytest tests/api -m live -q` (against `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`) → Exit `0` (`29 passed, 1 skipped, 13 deselected, 1 warning in 0.55s`)
- `python -m unittest discover -s tests -p '*unittest.py' -v` (base Python `3.14.10`) → Exit `1` (`43` collected: `41` passed, `1` skipped, `1` import error in `test_point_dataset_v1_unittest` for missing `urllib3`)
- `.brain/SHA256SUMS.txt` check (`Windows-11-10.0.26340-SP0`, Python `3.14.10`, `core.autocrlf=true`) → `entries=114 missing=1 (./backend/README.md) mismatches=29`

## Findings with Severity

- **`SEC-QA-003A` (HIGH — `backend/app/`, `AUTH-CTRL`):** `backend/app/` has no authentication or RBAC (`Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_SECURITY_AUDIT.md`). **Public deployment blocked** until auth/RBAC is implemented.
- **`SEC-QA-003B` (Info — `backend/castguard/`):** Legacy `127.0.0.1` synthetic-replay-only prototype has no auth/rate-limiting; acceptable for local synthetic replay only.
- **`SEC-QA-001` (Medium — Open):** `.brain/SHA256SUMS.txt` is stale (`entries=114 missing=1 mismatches=29` on Windows CRLF checkout; line-ending-dependent, plus new/updated files on `main` and this branch).
- **`SEC-QA-002` (Low — Open):** FastAPI `pytest` suites now pass in `.venv` (`requirements.txt`); running `unittest discover` outside `.venv` in base Python `3.14.10` still fails on `test_point_dataset_v1_unittest` due to missing `urllib3`.
- **`SEC-QA-004` (Low — Open; Owner: data/ML + backend workstreams):** `data/reports/phase5_synthetic_validation/registry.json` stores `bundle_dir` with Windows backslashes and `backend/model_training/versioning.py` (line 166) calls `Path(rec.bundle_dir)`. `backend/tests` passed `106/106` on Windows, but Linux cross-platform evidence shows `MISSING_BUNDLE_MANIFEST`.

## Limitations & Unresolved Risks

- Synthetic replay proves software-path behavior only; `model_training`, `live_ingestion`, and `production_deployment` remain `NOT_AUTHORIZED`.
- Full evidence report: [docs/SECURITY_QA_REPORT.md](../../docs/SECURITY_QA_REPORT.md).
