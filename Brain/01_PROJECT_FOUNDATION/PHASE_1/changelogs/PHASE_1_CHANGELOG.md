# CASTGUARD — Phase 1 Changelog

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Scope:** Authorized Phase 1 Backend Foundation (`1.1–1.10`)  
**Date:** `2026-12-02`

---

## Added

### Package & Application Code (`16` `.py` files under `backend/`)
- [backend/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/__init__.py)
- [backend/app/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/__init__.py)
- [backend/app/main.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py)
- [backend/app/api/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/__init__.py)
- [backend/app/api/routes/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/__init__.py)
- [backend/app/api/routes/health.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/health.py)
- [backend/app/core/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/__init__.py)
- [backend/app/core/config.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/config.py)
- [backend/app/core/logging.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/logging.py)
- [backend/app/core/exceptions.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/exceptions.py)
- [backend/app/schemas/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/schemas/__init__.py)
- [backend/app/schemas/common.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/schemas/common.py)
- [backend/app/services/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/services/__init__.py)
- [backend/app/services/health_service.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/services/health_service.py)
- [backend/app/utils/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/utils/__init__.py)
- [backend/app/utils/redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/utils/redaction.py)

### Automated Tests (`5` `.py` files under `backend/tests/`)
- [backend/tests/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/__init__.py)
- [backend/tests/test_config.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_config.py)
- [backend/tests/test_logging_and_redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_logging_and_redaction.py)
- [backend/tests/test_schemas.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_schemas.py)
- [backend/tests/test_app_health_and_security.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/test_app_health_and_security.py)

### Configuration & Dependency Manifests
- [.env.example](file:///D:/Jalpaiguri%20Hackathon/.env.example)
- [backend/requirements.txt](file:///D:/Jalpaiguri%20Hackathon/backend/requirements.txt)

### Documentation (`10` Sub-Phase Docs + `5` Root Closure Deliverables)
- `backend/docs/phase_01_backend_foundation/1.1_repository_setup.md` through `1.10_documentation_setup.md`
- [PHASE_1_IMPLEMENTATION_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/implementation/PHASE_1_IMPLEMENTATION_REPORT.md)
- [PHASE_1_TEST_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/reports/PHASE_1_TEST_REPORT.md)
- [PHASE_1_CHANGELOG.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/changelogs/PHASE_1_CHANGELOG.md)
- [PHASE_1_VERIFICATION_MATRIX.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/verification/PHASE_1_VERIFICATION_MATRIX.md)
- [PHASE_1_FINAL_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_1_FINAL_SUMMARY.json)

## Modified

- [requirements.txt](file:///D:/Jalpaiguri%20Hackathon/requirements.txt) — Added pinned Phase 1 FastAPI/ASGI packages (`fastapi==0.165.0`, `uvicorn==0.55.0`, `pydantic==2.14.4`, `pydantic-settings==2.16.3`, `httpx==0.29.0`, and transitive dependencies) while preserving every Phase 0 pin untouched.
- [.gitignore](file:///D:/Jalpaiguri%20Hackathon/.gitignore) — Added `*.pem`, `*.key`, `secrets/`, and `*.log` while preserving Phase 0 data/backup ignore rules and `!.env.example`.
- [backend/backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) — Updated Phase Overview and added Phase 1 Sub-Phase Tracking Table (`1.1–1.10`) plus Phase 1 Closure cross-references.

## Preserved Untouched

- `backend/model_training/` (all Phase 0 verification scripts and `23` tests)
- `data/raw/`, `data/processed/`, `data/reports/`, `backups/`, `audit/`, `.git/`
- `PHASE_0_FINAL_CLOSURE_REPORT.md`, `PHASE_0_FINAL_ISSUE_REGISTER.md`, `PHASE_0_PROJECT_OWNER_DECISION_REGISTER.md`, `PHASE_0_FINAL_SUMMARY.json`
