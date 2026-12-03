# CASTGUARD Phase 7 — Security, Isolation & Startup Report

1. **Verification Label Isolation:** `TrustedCaseRepository` physically isolates `OfflineVerificationRecord` (`y_bust`, `obs_imd_mm`) from `TrustedScoringCase` and refuses any manifest record containing `FORBIDDEN_FUTURE_OR_TARGET_FIELDS`.
2. **Path Traversal & Client Override Ban:** `CaseReplayScoreRequest` enforces `^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$` and `extra="forbid"`, blocking path traversal, client-supplied artifact paths, target definitions, or threshold overrides.
3. **Remediated Secret/Path/Traceback Sanitization (`REM-01`..`REM-03`):** Zero local paths in `artifact_integrity.py`, `response_invariants.py` rejects paths & tracebacks case-insensitively, error handlers return sanitized `400`/`404`/`422`/`503`/`500` JSON with `X-Correlation-ID`.
4. **Auth & Deployment Boundary Note (`AUTH-CTRL`):** No user authentication/RBAC layer is currently implemented; public deployment exposing non-public/restricted cases remains `BLOCKED` until access controls & `C5` permissions exist.
5. **Cold Startup & Dependency Health:** `from backend.app.main import app; app.openapi()` succeeded (`OPENAPI_SCHEMA_OK: 4`), `pip check` exited `0`, `.env` absent, CORS strictly allowlisted in `config.py`.
