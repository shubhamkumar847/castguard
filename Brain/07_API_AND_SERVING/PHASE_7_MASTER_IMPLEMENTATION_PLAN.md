# CASTGUARD Phase 7 — Master Implementation Plan (`7.1–7.12`)

## Step 1 & Step 2 — Phase 6 Audit & Safety Remediation
- Remediate `REM-01` (`P6-ENG-002`: remove filesystem path strings from `mismatch_details` & harden `response_invariants.py` against path/traceback exposure), re-verify all `21/21` Phase 6 tests.

## Part 1 — API Architecture & Trusted Data Access (`7.1–7.4`)
- `7.1` Strict clean separation across `routes/`, `schemas/`, `repositories/`, `services/`, and `backend/runtime/`.
- `7.2` `CaseReplayRequest` (`case_id` strict safe regex + optional `expected_feature_schema_version`), supporting backward-compatible inline `ReliabilityScoreRequest` with documented deprecation/migration note.
- `7.3` `ReliabilityScoreResponse` guaranteeing `status`, `label`, `p_bust`, `abstained`, `target_id`, `evidence`, `reason_codes`, `provenance`, PLUS all Phase 6 invariants & Phase 3 legacy keys.
- `7.4` `TrustedCaseRepository` (`backend/app/repositories/case_repository.py`): immutable SHA-256 manifest-backed case store with strict `VerificationRecord` vs `TrustedScoringCase` separation, path-traversal guard, and explicit `UnknownCaseError` (`404`).

## Part 2 — Model Serving & Runtime Orchestration (`7.5–7.8`)
- `7.5` `TrustedModelLoader` (`backend/runtime/inference/model_loader.py`): verified loading, checksum/version cache invalidation, zero training at startup or per request, strict production vs synthetic isolation.
- `7.6` Prediction Service wrapper consuming resolved `TrustedScoringCase` + verified bundle cleanly via Phase 6 `prediction_service` & `calibration_service` without duplicating ML math.
- `7.7` Single authoritative deterministic orchestrator (`backend/app/services/reliability_service.py` / `RuntimeOrchestrator`) executing exact `Request -> Case Resolution -> Integrity Check -> Input Quality -> Scope -> Compatibility -> Model Loader -> Prediction -> Calibration -> Threshold Policy -> Decision -> Evidence/Reason Codes -> Provenance -> Global Invariants -> Response` sequence.
- `7.8` Full non-secret `provenance` block covering source case, product/version, timestamps, pipeline/feature schema/target, model/calibrator SHA-256s, policy, correlation ID, and software version.

## Part 3 — Operational API, Errors & Frontend Handoff (`7.9–7.12`)
- `7.9` Separate Liveness (`/api/v1/health`) vs full Component Readiness (`/api/v1/reliability/readiness`).
- `7.10` Thin hardened `POST /api/v1/reliability/score` handler (zero duplicate scoring routes).
- `7.11` Global sanitized error handlers (`400`, `404`, `422`, `503`, `500`) preserving correlation IDs and stripping internals/secrets/paths.
- `7.12` Complete reviewed OpenAPI specification + framework-neutral `PHASE_7_FRONTEND_API_HANDOFF.md` + Project Owner presentation & global regression verification (`Phase 0–7`).
