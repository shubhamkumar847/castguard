# CASTGUARD Phase 8 — Security Validation Audit (`8.13`)

**Audit Date:** `2026-12-03`  
**Audit Method:** Direct code inspection + CLI secret/Git checks + runtime security assertions (`test_security_boundaries_no_secrets_no_debug_in_prod_and_auth_absence`).

## 1. Audited Controls & Findings

| Area | Verified Evidence | Status | Severity | Finding & Recommendation |
| :--- | :--- | :--- | :--- | :--- |
| `.env` & Credential Hygiene | `Path('.env').exists() == False`; `.env.example` contains placeholders only (`__REPLACE_WITH_EARTHDATA_TOKEN__`); `Settings.safe_summary()` redacts secret fields | `PASS` | `INFO` | Keep `.env` untracked; populate credentials only in local protected secrets store |
| Git-Tracked Secrets / Data | `git ls-files` scan (`\.env$\|\.nc$\|\.grb2$\|\.pem$\|\.key$`) returned **0 matches**; `.gitignore` ignores `data/raw/`, `data/interim/`, `data/processed/`, `data/restricted/` | `PASS` | `INFO` | Preserved intact |
| Path Traversal & Input Tampering | `CaseReplayScoreRequest.case_id` & `TrustedCaseRepository.validate_case_id` enforce `^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$` and `extra="forbid"` | `PASS` | `INFO` | Traversal (`../`), Windows paths, client thresholds, and verification labels blocked (`422`) |
| Path, Secret & Traceback Leaks | `artifact_integrity.py` omits local `bundle_dir`; `response_invariants.py` rejects secrets, Windows/POSIX drive paths & `Traceback`; `exceptions.py` sanitizes `400/404/422/503/500` | `PASS` | `INFO` | Confirmed by Phase 6 `REM-01` & Phase 8 `404` error test (`D:\` & `Traceback` absent) |
| Model & Case Integrity | `TrustedModelLoader` verifies bundle SHA-256 digests (`ARTIFACT_CHECKSUM_MISMATCH`) & rejects `v0.1.0-synth` in prod (`ARTIFACT_SYNTHETIC_IN_PROD`); `TrustedCaseRepository` isolates `OfflineVerificationRecord` | `PASS` | `INFO` | Zero startup/request model training; zero verification label access in scoring paths |
| Debug Mode Safeguards | `Settings` validator forbids `debug=True` in `production` & forbids `*` CORS in `production`/`staging`; FastAPI initialized with `debug=False` | `PASS` | `INFO` | Verified in `config.py` and `main.py` |
| Case ID Enumeration (`AUTH-CTRL`) | Unknown `case_id` returns `404 CASE_NOT_FOUND` (minimal info); **however, API has NO authentication or RBAC (`AUTH-CTRL` = `ABSENT_NOT_IMPLEMENTED`)** | **`OPEN_FINDING`** | **`HIGH`** | **Public deployment blocked.** Implement JWT/OAuth2/API-key auth & per-role access control before exposing non-public replay cases or production scoring endpoints |
| Restricted IMD Permissions (`C5`) | Bulk multi-year IMD research terms unapproved (`C5=OPEN`) | **`BLOCKED`** | **`HIGH`** | Do not ingest bulk restricted data or expose IMD observation series publicly |
