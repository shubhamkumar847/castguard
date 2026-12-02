# CASTGUARD Phase 6 — Master Implementation Plan

**Phase:** `6` (`6.1–6.12`)  
**Code Package:** `backend/runtime/` (integrated cleanly with `backend/app/`)  
**Test Package:** `backend/tests/runtime/`

## Execution Parts

### Part 1 — Runtime Input & Compatibility Foundation (`6.1–6.3`)
- `6.1` Input Quality Validation (`backend/runtime/validation/input_quality.py`)
- `6.2` Supported Scope Validation (`backend/runtime/validation/scope_validator.py`)
- `6.3` Model, Feature Schema, Target & Artifact Compatibility (`backend/runtime/safeguards/artifact_integrity.py`, `backend/runtime/validation/compatibility.py`)
- Gate: Part 1 tests + Part 1 reports before Part 2.

### Part 2 — Prediction, Decision Policy & User-Facing States (`6.4–6.8`)
- `6.4` Prediction & Calibration Service (`backend/runtime/inference/prediction_service.py`, `calibration_service.py`)
- `6.5` Versioned Threshold Policy Framework (`backend/runtime/decision/threshold_policy.py`)
- `6.6` `TRUST`, `6.7` `CAUTION`, `6.8` `ABSTAIN` Decision Logic (`backend/runtime/decision/decision_engine.py`)
- `6.9` Centralized Stable Reason-Code Registry (`backend/runtime/decision/reason_codes.py`) used natively by Parts 1–3.
- Gate: Part 2 tests + Part 2 reports before Part 3.

### Part 3 — Evidence, Invariants, API Integration & Safety Verification (`6.9–6.12`)
- `6.10` Evidence Builder & Grounded Explanations (`backend/runtime/evidence/evidence_builder.py`, `explanation_service.py`)
- `6.11` Global Response Invariants (`backend/runtime/safeguards/response_invariants.py`)
- Unified Runtime Orchestrator (`backend/runtime/engine.py`) + Backward-Compatible FastAPI Integration (`backend/app/core/config.py`, `backend/app/schemas/reliability.py`, `backend/app/services/reliability_service.py`, `backend/app/api/routes/reliability.py`)
- `6.12` Comprehensive Unit & End-to-End Safety Tests (`backend/tests/runtime/`) + Full Regression Suite (`Phase 0–6`).
- Stretch: Document Advanced OOD beyond range/schema/missingness checks cleanly as `DEFERRED` unless Phase 5 reference stats & owner policy are authorized.
