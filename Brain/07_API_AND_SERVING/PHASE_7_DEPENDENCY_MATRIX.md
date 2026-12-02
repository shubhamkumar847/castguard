# CASTGUARD Phase 7 — Dependency Matrix (`7.1–7.12`)

| Subphase | Upstream Dependencies | Downstream Dependents | Blockers / Notes |
| :--- | :--- | :--- | :--- |
| `7.1` API Architecture | Phase 1 FastAPI, Phase 6 `backend/runtime/` | `7.2–7.12` | No circular imports permitted |
| `7.2` Request Schema | `4.7_feature_schema_v1`, `7.1` | `7.4`, `7.7`, `7.10`, `7.12` | Rejects paths & target labels |
| `7.3` Response Schema | `6.11` invariants, `7.1` | `7.7`, `7.10`, `7.12` | Backward compatible with Phase 3/6 |
| `7.4` Trusted Case Repository | `7.1`, `7.2`, C1–C3 contracts | `7.7`, `7.8`, `7.9` | Bulk IMD multi-year cases await `C5` |
| `7.5` Model Loader | `5.9–5.10`, `6.3`, `artifact_integrity.py` | `7.6`, `7.7`, `7.9` | Prod bundles await `C4`, `C5`, `P5-LGBM-CFG` |
| `7.6` Prediction Service | `6.4`, `7.4`, `7.5` | `7.7` | Reuses Phase 5/6 prediction & calibration |
| `7.7` Runtime Orchestration | `6.1–6.11`, `7.4–7.6` | `7.10` | Enforces exact execution sequence |
| `7.8` Provenance | `7.4`, `7.5`, `7.7` | `7.3`, `7.10`, `7.12` | Strips filesystem paths & secrets |
| `7.9` Health & Readiness | `7.4`, `7.5`, `6.5` | `7.12` | Readiness stays `not_ready` while `C4`/`C5` open |
| `7.10` Score Endpoint | `7.2`, `7.3`, `7.7`, `7.11` | `7.12` | Single `POST /api/v1/reliability/score` |
| `7.11` Safe Error Handling | `backend/app/core/exceptions.py`, `7.4`, `7.5` | `7.10`, `7.12` | Maps `400`, `404`, `422`, `503`, `500` safely |
| `7.12` OpenAPI & Frontend Handoff | `7.1–7.11` | Future Phase 8 Frontend | Framework-neutral HTTP/JSON contract |
