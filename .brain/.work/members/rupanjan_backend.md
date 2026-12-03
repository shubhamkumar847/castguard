# Rupanjan — Backend

- Branch: `feature/backend-castguard-foundation` (synced with `origin/main` at `ca0f59b` and `origin/feature/area-dataset-v2` at `a86f968`)
- Status: `COMPLETE_WITH_OPEN_GATES` (Phase 0–8 backend engineering, starter scripts, API verification suite, and frontend/data branch sync verified; production activation & PR merge await explicit owner authorization)
- Scope: FastAPI serving layer (`backend/app/`), Phase 3 data/causality pipelines (`backend/pipelines/`), Phase 4 target/feature engineering (`backend/phase4_target/`, `backend/phase4_features/`), Phase 5 training/calibration pipeline (`backend/model_training/`), Phase 6 runtime reliability engine (`backend/runtime/`), local launcher (`START_BACKEND/`), automated API suite (`tests/api/`, `scripts/RUN_API_TESTS.bat`), and Brain documentation (`Brain/`, [`PHASE_8_FINAL_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_FINAL_REPORT.md))

## Owned deliverables

- FastAPI application & v1 API routes (`backend/app/main.py`, `backend/app/api/routes/{health,reliability}.py`, `backend/app/schemas/{common,reliability}.py`, `backend/app/core/{config,exceptions,logging}.py`, `backend/app/repositories/case_repository.py`, `backend/app/services/{health_service,reliability_orchestrator,reliability_service}.py`): serves `GET /api/v1/health`, `GET /api/v1/reliability/readiness`, `GET /api/v1/cases`, `GET /api/v1/metadata/contract`, `POST /api/v1/reliability/score`, `/docs`, `/redoc`, `/openapi.json`
- Phase 3–6 backend engines & validators (`backend/pipelines/`, `backend/phase4_target/`, `backend/phase4_features/`, `backend/model_training/`, `backend/runtime/`) with deterministic fail-closed `TRUST`/`CAUTION`/`ABSTAIN` policy enforcement and exact `"No elevated bust signal"` TRUST wording aligned with `frontend/`
- One-click Windows starter & safe PID-verified shutdown system (`START_BACKEND/START.bat`, `STOP.bat`, `CONFIG.bat`, `runtime_runner.py`, `README.md`, root `START_BACKEND.bat`, `STOP_BACKEND.bat`)
- Automated Swagger & HTTP API test suite (`tests/api/{conftest,test_health_api,test_readiness_api,test_metadata_api,test_cases_api,test_reliability_score_api,test_openapi_contract,test_error_handling,test_security_boundaries}.py`, `scripts/RUN_API_TESTS.bat`, `scripts/generate_api_test_report.py`, `reports/api_tests/latest_api_test_report.md`)
- Phase 0–8 Brain architecture, scientific, security, provenance, runbook, frontend handoff, and runtime verification documentation (`Brain/00_MASTER_INDEX/` through `Brain/08_VALIDATION_AND_HANDOFF/`)

## Dependencies and handoffs

- Inputs received: Approved `C1–C3` (`Option A`: `GEFSv12_reforecast`, `2000–2019` `00 UTC`, `5` members `c00..p04`, Leads `1–9` lossless `03:00–03:00 UTC`, `4,964` Indian mainland `0.25°` cells); `origin/main` frontend & OpenAPI/label integration (`72334cb`, `ca0f59b`); Parinidhi `v2.1` offline area error-estimation modules (`a86f968`)
- Remaining external / governance dependencies: `C4` (`OPEN`), `C5` (`OPEN`), `P5-SPLIT-POLICY` (`PROPOSED`), `P5-LGBM-CFG` (`PROPOSED`), `P6-THRESHOLD-POLICY` (`PROPOSED`), `AUD-013` (`UNRESOLVED`), `ADV-OOD` (`DEFERRED`), and `AUTH-CTRL` (`ABSENT_NOT_IMPLEMENTED`)
- Outputs handed off: Running loopback backend contract (`http://127.0.0.1:8000`), verified OpenAPI 3.x specification (`5` API paths, `8` schemas, `0` broken `$ref`s), [`PHASE_8_FRONTEND_HANDOFF.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/08_VALIDATION_AND_HANDOFF/PHASE_8_FRONTEND_HANDOFF.md), and [`latest_api_test_report.md`](file:///D:/Jalpaiguri%20Hackathon/reports/api_tests/latest_api_test_report.md)

## Commands & verification evidence

- `.\.venv\Scripts\python.exe -m pip check`: `No broken requirements found.` (`rc=0`)
- `.\.venv\Scripts\python.exe -m pytest backend/tests backend/model_training/tests -q`: **`150 passed, 1 warning in 34.89s`** (`rc=0`)
- `.\.venv\Scripts\python.exe -m pytest tests/api -m live -q` (against live `http://127.0.0.1:8000`): **`29 passed, 1 skipped, 0 failed in 0.63s`** *(1 skipped: `test_live_score_registered_synthetic_replay_case`, because `registered_cases_count=0`)*
- `.\.venv\Scripts\python.exe -m pytest tests/api -m isolated -q`: **`13 passed, 0 failed in 0.61s`**
- `.\.venv\Scripts\python.exe -m pytest tests/test_infer_exploratory_area_v2_unittest.py -q`: **`8 passed in 5.20s`**
- `npm.cmd --prefix frontend test`: **`5 passed (5)`** (`src/test/reliability.test.tsx`)
- `npm.cmd --prefix frontend run build`: **`tsc -b && vite build` passed** (`279.43 kB` / `81.59 kB` gzip JS; `22.51 kB` / `4.97 kB` gzip CSS)
- `.\.venv\Scripts\python.exe .brain\tools\validate_brain.py` & `.\.venv\Scripts\python.exe scripts\check_causality.py`: both **`PASS`**

## Member-owned finalization checklist

- [x] Artifact scope is defined
- [x] Relevant tests/checks are run and recorded
- [x] Evidence and limitations are linked
- [ ] Reviewer/approval is recorded *(awaiting Project Owner / teammate review & `C4`/`C5` decisions)*
- [x] Branch is updated from `main` *(merged `origin/main` `ca0f59b` + `origin/feature/area-dataset-v2` `a86f968` into `feature/backend-castguard-foundation`)*
- [ ] PR or merge commit is identified *(awaiting explicit owner authorization to open PR / merge `feature/backend-castguard-foundation` into `main`)*
- [ ] Handoff to `main` is documented *(backend side branch synced & ready; final PR/merge handoff awaits owner command)*

## Current limitations & blockers

- Production calibrated `P(BUST)` scoring remains intentionally fail-closed (`status="not_ready"`, `scoring_ready=false`, `ABSTAIN` with `p_bust=null`) while `C4`, `C5`, `P5-SPLIT-POLICY`, `P5-LGBM-CFG`, `P6-THRESHOLD-POLICY`, and `AUD-013` remain open/proposed.
- Public deployment over non-public data remains blocked (`AUTH-CTRL` is `ABSENT_NOT_IMPLEMENTED`); local serving stays bound to `127.0.0.1:8000`.
- Baseline legacy test `tests/test_point_dataset_v1_unittest.py` requires `urllib3` from `origin/main`'s conda environment (excluded cleanly from core `.venv` pin parity `46/46`).

## Next action

Await explicit Project Owner command to open a PR / merge `feature/backend-castguard-foundation` into `main`, and formal `C4`/`C5`/policy/auth approvals before any Phase 9+ production activation.
