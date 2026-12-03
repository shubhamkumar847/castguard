# CASTGUARD Security & QA Report

- **Workstream:** Priyanshu — Security + Testing (`feature/priyanshu-security-testing`)
- **Reviewer / Approval Status:** `TODO` (pending peer/lead review)
- **Scope:** Security review, test strategy, QA evidence, release/security checks, and verification support for the CASTGUARD repository (synthetic replay backend, contracts, repository hygiene, and test suite).

---

## 1. Scope & Files Reviewed

- **Governance & Contracts:** `README.md`, `.brain/PROJECT.brain.json`, `.brain/.work/members/priyanshu_security_testing.md`, `.brain/tools/validate_brain.py`, `.brain/SHA256SUMS.txt`, `.brain/.work/contracts/v1/*.json`
- **Synthetic Replay Backend (`backend/castguard/`):** `config.py`, `errors.py`, `cases.py`, `scoring.py`, `responses.py`, `core.py`, `server.py`, `__init__.py`, `__main__.py`
- **FastAPI Backend (`backend/app/`):** `main.py`, `core/exceptions.py` (inspected for exception/CORS parity)
- **Frontend & Docs:** `frontend/README.md`, `frontend/index.html`, `docs/SYNTHETIC_REPLAY_RUNBOOK.md`, `backend/README.md`
- **Tests & Hygiene:** `tests/test_synthetic_replay_unittest.py`, `.gitignore`, `.env.example`, `requirements.txt`, `scripts/check_causality.py`

---

## 2. Security & Safety Checks Performed

### 2.1 Input Validation (`backend/castguard/server.py`, `backend/castguard/cases.py`, `backend/castguard/scoring.py`)
- **Malformed JSON:** Rejected with HTTP `400` (`INVALID_JSON`); non-object JSON payloads (e.g., `[]`) rejected with HTTP `400` (`INVALID_REQUEST_BODY`).
- **Missing / Empty / Unexpected Request Fields:** Missing or whitespace-only `case_id` rejected with HTTP `400` (`CASE_ID_REQUIRED`); unknown keys rejected with HTTP `400` (`UNEXPECTED_REQUEST_FIELDS`); invalid/mismatched `expected_feature_schema_version` rejected with HTTP `400`.
- **Unknown Case IDs:** Rejected with HTTP `404` (`UNKNOWN_CASE_ID`).
- **Case & Feature Validation:** Enforces `fixture_type == "SYNTHETIC_REPLAY_ONLY"`, required case fields, finite numeric `lat`/`lon` in `[-90, 90]` / `[-180, 180]` (rejecting `bool`/`NaN`), ISO-8601 `issue_time` and `valid_time` with `valid_time >= issue_time`, and finite numeric features (`ood_score`, `ensemble_spread`, `model_disagreement`).

### 2.2 API Safety
- **No Stack Trace Leakage:** Unhandled exceptions in `server.py` return HTTP `500` with `{"error": "INTERNAL_ERROR", "message": "An internal error occurred."}` and never include tracebacks or internal exception strings. (`backend/app/main.py` also sets `debug=False` and uses sanitized `register_exception_handlers`.)
- **No Secrets in Logs:** `castguard.http` logs only JSON lines with `method`, `path`, `status_code`, and `duration_ms`; headers (`Authorization`) and full request/response payloads are not logged.
- **File Paths, Deserialization & Execution:** Case loading uses `json.loads` (no `pickle`/`yaml.load`/`eval`/`exec`) from configured `CASTGUARD_CASES_PATH` (not user-supplied request paths). No external weather APIs or network calls exist in `backend/castguard/`.

### 2.3 CORS
- `CASTGUARD_ALLOWED_ORIGIN` defaults to `http://localhost:3000,http://127.0.0.1:3000` (exact-origin match only; no wildcard `*`).
- `Origin: null` (e.g., `file://`) is rejected by default and documented in `backend/README.md` and `docs/SYNTHETIC_REPLAY_RUNBOOK.md`.

### 2.4 Repository Hygiene
- `.gitignore` excludes `.env`, `.env.*` (except `!.env.example`), `*.pem`, `*.key`, `secrets/`, `data/raw/`, `data/interim/`, `data/processed/`, `__pycache__/`, `*.py[cod]`, `.venv/`, `node_modules/`, and model binaries.
- `git ls-files` confirmed zero tracked `.env`, `.pem`, `.key`, `secrets/`, or `__pycache__`/`*.pyc` files.
- `.env.example` contains only non-secret placeholders (`__REPLACE_WITH_EARTHDATA_TOKEN__` commented out).
- Research PDFs (`.brain/.research/papers/*.pdf`) and `deliverables/` are intentional tracked governance artifacts.

### 2.5 Backend Scientific & Causality Safety
- `validate_case()` rejects non-null `verification.value` at `t0`.
- `evaluate_reliability()` accepts only `features` and never reads `verification`.
- `build_reliability_response()` enforces `advisory_only: true`, `state in {"TRUST", "CAUTION", "ABSTAIN"}`, and `p_bust: null` for `ABSTAIN` (and for `SYNTHETIC_REPLAY_ONLY` fixtures).

---

## 3. Exact Validation Commands & Results

| Command | Result | Details |
| --- | --- | --- |
| `python .brain/tools/validate_brain.py` | **PASS** (exit `0`) | `PASS: CASTGUARD brain structure, schemas, fixture, and final assets are present.` |
| `python scripts/check_causality.py` | **PASS** (exit `0`) | `PASS: replay fixture contains no verification value at issue time` |
| `python -m compileall -q backend scripts tests` | **PASS** (exit `0`) | All Python modules in `backend/`, `scripts/`, and `tests/` compiled cleanly. |
| `python -m unittest tests.test_synthetic_replay_unittest -v` | **PASS** (exit `0`) | `Ran 28 tests in 0.693s — OK` (includes new tests for invalid features, non-object JSON/404 shape, no stack-trace leakage, and no secret/payload leakage in HTTP logs). |
| `python -m unittest discover -s tests -p '*unittest.py' -v` | **PARTIAL / FAIL** (exit `1`) | `Ran 43 tests in 1.004s — FAILED (errors=1, skipped=1)`: `test_point_dataset_v1_unittest` failed to import (`ModuleNotFoundError: No module named 'urllib3'` in `scripts/build_point_dataset_v1.py`); `test_point_scale_alignment_smoke_record` skipped (opt-in `CASTGUARD_RUN_REAL_DATA_TESTS=1` with `data/raw/`). All remaining 41 tests passed. |
| `.brain/SHA256SUMS.txt` verification script | **DRIFT DETECTED** | `entries=114 missing=1 mismatches=25` after prior team merges into `main`. |

---

## 4. Security & QA Findings

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| `SEC-QA-001` | **Medium** | `.brain/SHA256SUMS.txt` is out of sync with `main` (`1` missing path, `25` hash mismatches) following recent multi-branch merges. | Open (manifest update deferred to release/integration step so `main` files outside this branch's scope are not altered here). |
| `SEC-QA-002` | **Low** | `tests/test_point_dataset_v1_unittest.py` fails to import in the base Python environment due to missing `urllib3` (required by `scripts/build_point_dataset_v1.py`, which belongs to the separate `environment-data.yml` environment). | Open (environment separation / test-import guard needed in data workstream). |
| `SEC-QA-003` | **Info** | `backend/castguard/` synthetic replay endpoints have no authentication/rate-limiting because the service is restricted to `127.0.0.1` synthetic replay only. | Accepted for synthetic-only local prototype; must be revisited before any non-local deployment. |

---

## 5. Limitations & Unresolved Risks

- **Synthetic-only scope:** `backend/castguard/` is a deterministic synthetic replay prototype (`p_bust` is `null` in synthetic mode); it does not perform live NWP ingestion, model training, or empirical calibration, and proves software-path behavior only.
- **Unresolved risks:**
  1. `SHA256SUMS.txt` checksum drift (`SEC-QA-001`) until regenerated on `main`.
  2. `test_point_dataset_v1_unittest.py` and FastAPI `pytest` suites require `environment-data.yml` / backend dependencies (`urllib3`, `pydantic_settings`) (`SEC-QA-002`).
  3. `backend/app/` public deployment is blocked until `AUTH-CTRL` (`HIGH`) is implemented (`SEC-QA-003A`).

---

## Revision 2 (Follow-up to `beb69d4`)

### What Changed and Why
1. **Flaky Test Fix (`tests/test_synthetic_replay_unittest.py`):**
   - Root cause: `backend/castguard/server.py` writes the HTTP response (`self.wfile.write`) before calling `_log_request`, allowing the client to return before the `castguard.http` log record is emitted.
   - Fix (test-only): kept `with self.assertLogs("castguard.http", level=logging.INFO)` open and polled `captured.records` in `0.01s` increments up to `2.0s` before exiting the context.
   - Stability proof (`1..20 | ForEach-Object { python -m unittest tests.test_synthetic_replay_unittest 2>&1 | Select-Object -Last 1 }`): **`20/20 OK`**.

2. **FastAPI Serving Backend Review (`backend/app/`):**
   - Inspected `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/logging.py`, `backend/app/core/exceptions.py`, and `Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_SECURITY_AUDIT.md`.
   - Existing test coverage mapped by control:
     - Malformed JSON, missing/unexpected fields, unknown `case_id`, invalid timestamps/locations/features: `tests/api/test_error_handling.py`, `tests/api/test_reliability_score_api.py`, `backend/tests/phase7/test_api_score_errors_and_openapi.py`.
     - No stack traces or path/secret leaks in errors or logs: `backend/tests/test_app_health_and_security.py`, `backend/tests/test_logging_and_redaction.py`, `tests/api/test_security_boundaries.py`.
     - No user-controlled file paths, unsafe deserialization, or outbound calls; `TrustedCaseRepository` blocks `../` traversal and isolates `OfflineVerificationRecord` (`t0` causality): `tests/api/test_security_boundaries.py`, `backend/tests/phase8/test_phase8_replay_provenance_and_security.py`.
     - Localhost-only CORS defaults (`*` forbidden in `production`/`staging`; `Origin: null` blocked): `backend/app/core/config.py`, `tests/api/test_security_boundaries.py`.
     - Response schema compliance and `ABSTAIN` (`p_bust: null`, `abstained: true`) invariants: `backend/tests/runtime/test_response_invariants.py`, `tests/api/test_reliability_score_api.py`.
   - Pytest execution in this base environment (`Windows-11-10.0.26340-SP0`, Python `3.14.10`):
     - `python -m pytest tests/api -m isolated` → Collection error (`ModuleNotFoundError: No module named 'pydantic_settings'`).
     - `python -m pytest backend/tests --ignore=backend/tests/phase8/test_phase8_readers_and_alignment.py` → `12` collection errors (`ModuleNotFoundError: No module named 'pydantic_settings'`).
     - `python -m pytest tests/api -m live` → **`NOT RUN`** (`backend.app.main:app` cannot start without `pydantic_settings`).

3. **Reconciled Auth Findings:**
   - **`SEC-QA-003A` (HIGH — `backend/app/`, `AUTH-CTRL`):** Consistent with `Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_SECURITY_AUDIT.md`, `backend/app/` has no authentication or RBAC (`ABSENT_NOT_IMPLEMENTED`). **Public deployment is blocked** until auth/RBAC is implemented.
   - **`SEC-QA-003B` (Info — `backend/castguard/`):** Legacy `127.0.0.1` synthetic-replay-only prototype has no auth/rate-limiting; acceptable only for local synthetic replay.

4. **Updated Findings (`SEC-QA-001` & `SEC-QA-002`):**
   - **`SEC-QA-001` (Medium — Open):** `.brain/SHA256SUMS.txt` is stale. Mismatch counts are line-ending-dependent (e.g., LF vs CRLF checkouts). Observed on `Windows-11-10.0.26340-SP0`, Python `3.14.10`, `git config core.autocrlf=true`: `entries=114 missing=1 (./backend/README.md) mismatches=26` (plus further drift from new/updated files on `feature/priyanshu-security-testing`).
   - **`SEC-QA-002` (Low — Open):** `tests/` data and ML unittest modules and `backend/app/` pytest suites require `environment-data.yml` / backend dependencies; missing modules observed in this run: `urllib3`, `pydantic_settings`.

5. **Governance Records Updated:**
   - Updated `.brain/.report/security_review.md`, `.brain/.report/phase_p3_gate.md`, `.brain/.work/phase_register.csv` (`P3` row only, `human_approval=PENDING`), and `.brain/.work/members/priyanshu_security_testing.md`.

---

## Revision 3 (Follow-up to `be94c84`)

### 1. Flaky-Test Root Cause & 100-Run Proof
- **Correction to Revision 2 (`20/20` claim):** A 20-run sample was insufficient and masked an intermittent race (`5` failures in `80` full-suite runs on Linux; `40/40` when run alone).
- **Real root cause:** `backend/castguard/server.py` logs after writing the HTTP response (`self.wfile.write`), so a stale log record from an earlier test (e.g. a `400` from `test_non_object_json_and_unknown_endpoint_error_shape`) can arrive inside `test_no_secret_or_payload_leakage_in_http_logs`'s `assertLogs` window. The previous polling loop stopped as soon as *any* record appeared.
- **Fix (test-only in `tests/test_synthetic_replay_unittest.py`):** Polled `captured.records` up to `2.0s` until a record matching `method == "POST"`, `path == "/api/v1/reliability/score"`, `status_code == 200` appears; replaced the total record count check with `len(matching) == 1`; preserved key checks (`method`, `path`, `status_code`, `duration_ms`) and asserted no captured record (stale or matching) leaks the bearer token, `"Authorization"`, or payload field names (`ensemble_spread`).
- **100-run stability proof:**
  `1..100 | ForEach-Object { $out = (python -m unittest tests.test_synthetic_replay_unittest 2>&1); if ($LASTEXITCODE -eq 0) { "PASS" } else { "FAIL" } } | Group-Object | Select-Object Name,Count` → **`100/100 PASS` (`0` failures)**.

### 2. FastAPI Test Suites in `.venv` (`requirements.txt`)
- Created `.venv` (`python -m venv .venv`) and installed full `requirements.txt` (`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, exit `0`). Verified `.venv` is excluded by `.gitignore` (`.gitignore:34:.venv/`) and not tracked by git.
- `.\.venv\Scripts\python.exe -m pytest tests/api -m isolated -q` → Exit `0` (**`13 passed, 30 deselected, 1 warning in 0.88s`**).
- `.\.venv\Scripts\python.exe -m pytest backend/tests --ignore=backend/tests/phase8/test_phase8_readers_and_alignment.py -q` → Exit `0` (**`106 passed, 1 warning in 11.01s`**).
- `.\.venv\Scripts\python.exe -m pytest tests/api -m live -q` (against `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`) → Exit `0` (**`29 passed, 1 skipped, 13 deselected, 1 warning in 0.69s`**).

### 3. Updated & New Findings
- **`SEC-QA-002` (Updated — Low, Open):** All FastAPI `pytest` suites (`isolated`, `backend/tests`, and `live`) now run and pass in `.venv` (`requirements.txt`). When running `unittest discover` in the base Python `3.14.10` environment outside `.venv`, `tests/test_point_dataset_v1_unittest.py` still errors on import (`ModuleNotFoundError: No module named 'urllib3'`).
- **`SEC-QA-004` (New — Low, Open; Owner: data/ML + backend workstreams):** Cross-platform path portability defect: `data/reports/phase5_synthetic_validation/registry.json` (line 11) stores `bundle_dir` with Windows backslashes (`data\\reports\\phase5_synthetic_validation\\bundle_v0_1_0_synth`), and `backend/model_training/versioning.py` (line 166) builds `Path(rec.bundle_dir)`. `backend/tests/runtime/test_compatibility.py::test_compatibility_passes_for_verified_synthetic_bundle_in_test_mode` passed on Windows (`106 passed`), whereas cross-platform evidence on Linux shows `MISSING_BUNDLE_MANIFEST`.

---

## Revision 4 (Post-Merge Verification on `origin/main` `e1c9edf`)

- **Branch synchronization:** `origin/main` advanced from `79dc4f4` to `e1c9edf`. Merged `origin/main` into `feature/priyanshu-security-testing` cleanly (`Merge made by the 'ort' strategy.`, zero conflicts).
- **Re-verified results on merged state (`e1c9edf` + `11f0ce5`):**
  - `python .brain/tools/validate_brain.py` → Exit `0` (`PASS`)
  - `python scripts/check_causality.py` → Exit `0` (`PASS`)
  - `python -m compileall -q backend scripts tests` → Exit `0`
  - `python -m unittest tests.test_synthetic_replay_unittest -v` → Exit `0` (`28/28 OK`)
  - 100x repeat of `tests.test_synthetic_replay_unittest` → Exit `0` (**`100/100 PASS`**)
  - `.\.venv\Scripts\python.exe -m pytest tests/api -m isolated -q` → Exit `0` (`13 passed, 30 deselected, 1 warning in 0.76s`)
  - `.\.venv\Scripts\python.exe -m pytest backend/tests --ignore=backend/tests/phase8/test_phase8_readers_and_alignment.py -q` → Exit `0` (`106 passed, 1 warning in 11.62s`)
  - `.\.venv\Scripts\python.exe -m pytest tests/api -m live -q` (against `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`) → Exit `0` (`29 passed, 1 skipped, 13 deselected, 1 warning in 0.55s`)
  - `.brain/SHA256SUMS.txt` check (`Windows-11-10.0.26340-SP0`, Python `3.14.10`, `git config core.autocrlf=true`) → `entries=114 missing=1 (./backend/README.md) mismatches=29` (increased from `26` in Revision 3 because `origin/main` `e1c9edf` updated additional tracked files).
