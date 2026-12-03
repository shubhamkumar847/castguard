# CASTGUARD Phase 7 — Mandatory Pre-Execution Audit of Phase 6

**Audit Date:** `2026-12-03`  
**Phase Scope:** `7.1–7.12` (API Architecture, Trusted Case Replay, Model Serving, Orchestration, Provenance, Health, Score Endpoint, Safe Errors, OpenAPI & Frontend Handoff)  
**Canonical Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

---

## 1. Phase 6 Verified Baseline State

- **Regression Baseline:** `132 passed, 1 warning in 39.19s` (`21` Phase 6 safety tests + `111` Phase 0–5 tests), `pip check` exited `0` (`No broken requirements found.`), OpenAPI generation verified (`4` endpoints), `.env` absent.
- **Workspace Reality Check:** Existing directories at root: `backend/`, `Brain/`, `data/`, `audit/`, `backups/`, `.venv/`. **No frontend application exists in the repository**, so Phase 7.12 (`PHASE_7_FRONTEND_API_HANDOFF.md`) MUST supply a framework-neutral HTTP/JSON integration contract without assuming React/Vue/Next.js or modifying non-existent frontend code.
- **Reusable Phase 6 Runtime Modules (`backend/runtime/`):**
  - Input validation (`6.1`): `backend/runtime/validation/input_quality.py` (`validate_runtime_input`)
  - Scope validation (`6.2`): `backend/runtime/validation/scope_validator.py` (`validate_supported_scope`)
  - Artifact integrity & compatibility (`6.3`): `backend/runtime/safeguards/artifact_integrity.py`, `backend/runtime/validation/compatibility.py`
  - Inference & calibration (`6.4`): `backend/runtime/inference/prediction_service.py`, `calibration_service.py`
  - Policy & decisions (`6.5–6.9`): `backend/runtime/decision/{threshold_policy.py, decision_engine.py, reason_codes.py}`
  - Evidence & invariants (`6.10–6.11`): `backend/runtime/evidence/{evidence_builder.py, explanation_service.py}`, `backend/runtime/safeguards/response_invariants.py`, `backend/runtime/engine.py`
- **Existing FastAPI Surface (`backend/app/`):** `GET /api/v1/health`, `POST /api/v1/reliability/score`, `GET /api/v1/reliability/readiness`, `GET /api/v1/metadata/contract`.

---

## 2. Phase 6 Audit Findings (`Categories A–D`)

| ID | Category | Exact File & Function | Evidence | Severity | Impact on Phase 7 | Fix Without Owner Approval? | Corrective Action | Verification Test | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P6-ENG-001` | **A. Engineering** | `backend/app/schemas/reliability.py` & `backend/app/api/routes/reliability.py` | Only inline meteorological payload accepted; no `CaseRepository` or `case_id` replay contract exists; no label isolation at repository boundary | `HIGH` | Phase 7 `7.2–7.4` & `7.10` require `case_id` replay with label isolation | Yes | Implement `TrustedCaseRepository` (`backend/app/repositories/case_repository.py`) + backward-compatible `CaseReplayScoreRequest \| ReliabilityScoreRequest` | Unit repo tests (unknown case, corrupt record, path traversal, label isolation) + endpoint tests | `PENDING_PHASE_7` |
| `P6-ENG-002` | **A. Engineering** | `backend/runtime/safeguards/artifact_integrity.py` (`load_and_verify_runtime_bundle`) & `backend/runtime/safeguards/response_invariants.py` (`enforce_response_invariants`) | `mismatch_details` includes local directory path `f"... in {bundle_dir}"`; `response_invariants.py` checks secrets but does NOT block leaked stack traces or absolute drive paths | `MEDIUM` | API safety prohibits exposing local filesystem paths or stack traces | Yes | Sanitize `bundle_dir` error strings to basenames/safe messages and add drive/path/traceback regex guards to `response_invariants.py` | Security invariant tests confirming zero local paths/tracebacks in API & engine outputs | `REMEDIATE_STEP_2` |
| `P6-INT-001` | **B. Integration** | `backend/app/services/reliability_service.py` (`build_readiness_status`) | Readiness reports Stage 3.8/3.9 boolean flags only; ignores Phase 6 bundle integrity, `CaseRepository` status, `threshold_policy` approval status, and `compatibility` | `MEDIUM` | `7.9` requires full component-level readiness (`model`, `calibrator`, `policy`, `case_repository`) | Yes | Extend `ReliabilityReadinessResponse` & `build_readiness_status` additively to surface component states cleanly | `test_health_and_readiness.py` checking unavailable/unapproved/degraded component telemetry | `REMEDIATE_PHASE_7` |
| `P6-INT-002` | **B. Integration** | `backend/app/core/exceptions.py` (`validation_exception_handler`) | Malformed JSON (`json_invalid`) emits HTTP `422` alongside schema validation errors; no dedicated `404`/`503` domain error classes cleanly registered | `MEDIUM` | `7.11` expects distinct `400` malformed JSON, `422` schema error, `404` unknown case, `503` dependency unavailable, `500` internal error | Yes | Map `json_invalid` -> HTTP `400 MALFORMED_JSON` & add sanitized domain exception classes (`UnknownCaseError`, `ArtifactDependencyUnavailableError`) | Safe error-handling integration tests (`400`, `404`, `422`, `503`, `500`) | `REMEDIATE_PHASE_7` |
| `P6-ENG-003` | **A. Engineering** | `backend/runtime/inference/` (missing `model_loader.py`) | Bundle loading is stateless disk read per call without explicit lifecycle `ModelLoader`, version-change cache invalidation, or readiness inspection API | `MEDIUM` | `7.5` requires reusable verified `ModelLoader` with cache invalidation & zero startup training | Yes | Implement `TrustedModelLoader` (`backend/runtime/inference/model_loader.py`) wrapping `artifact_integrity.py` & `compatibility.py` | `test_model_loader.py` (cache hit, checksum tamper invalidation, version bump reload, prod-vs-synth reject) | `PENDING_PHASE_7` |
| `P6-SCI-001` | **C. Scientific Blocker** | `backend/runtime/configs/threshold_policy_default.yaml`, `backend/app/core/config.py` | `C4` (`OPEN`), `C5` (`OPEN`), `P5-SPLIT-POLICY` (`PROPOSED`), `P5-LGBM-CFG` (`PROPOSED`), `P6-THRESHOLD-POLICY` (`PROPOSED`), `AUD-013` (`UNRESOLVED`) | `CRITICAL` | Blocks production `TRUST`/`CAUTION` scoring; default production server stays `ABSTAIN` | **No** (Requires Project Owner approval) | Keep all gates fail-closed; document blockers honestly | `test_runtime_integration.py` confirms production fails closed to `ABSTAIN` | `BLOCKED_PRESERVED` |
| `P6-OPS-001` | **D. Operational** | `data/reports/phase5_synthetic_validation/`, Phase 6 Stretch `6` | No scientifically approved model/IMD multi-year dataset; only `v0.1.0-synth` exists; advanced OOD detector `DEFERRED` | `HIGH` | Readiness remains `not_ready` (`ABSTAIN` active) until real approved artifacts exist | **No** | Isolate synthetic fixture to test mode only (`ARTIFACT_SYNTHETIC_IN_PROD`); mark OOD `DEFERRED` | `test_compatibility.py` + `test_readiness` | `DEFERRED_PRESERVED` |

---

## 3. Target Phase 7 Architecture & Planned Files

- **Reuse Existing Modules Without Duplication:** `backend/runtime/{engine.py, validation/*, safeguards/*, inference/*, decision/*, evidence/*}`, `backend/app/{main.py, core/config.py, core/exceptions.py, api/routes/*, services/*}`.
- **Phase 6 Remediation Scope (Step 2):** Harden `backend/runtime/safeguards/artifact_integrity.py` & `backend/runtime/safeguards/response_invariants.py` (`P6-ENG-002`).
- **Phase 7 New / Extended Modules:**
  - Part 1 (`7.1–7.4`): `backend/app/repositories/{__init__.py, case_repository.py}`, additive schemas in `backend/app/schemas/reliability.py` (preserving legacy `ReliabilityScoreRequest` while adding `CaseScoreRequest` & `TrustedCase` DTOs + `status`/`target_id`/`provenance` response fields).
  - Part 2 (`7.5–7.8`): `backend/runtime/inference/model_loader.py` (`TrustedModelLoader`), `backend/app/services/reliability_orchestrator.py` (authoritative deterministic orchestrator reusing `RuntimeReliabilityEngine`), enriched provenance builder reusing Phase 6 bundle/case provenance.
  - Part 3 (`7.9–7.12`): `backend/app/core/exceptions.py` (`400`/`404`/`422`/`503`/`500`), `backend/app/services/{health_service.py, reliability_service.py}`, `backend/app/api/routes/reliability.py` (preserving single `POST /api/v1/reliability/score`, `GET /api/v1/reliability/readiness`, `GET /api/v1/metadata/contract`, `GET /api/v1/health` with optional `/api/v1/health/live` or enriched `/health` & `/readiness`), plus full OpenAPI & `PHASE_7_FRONTEND_API_HANDOFF.md`.
