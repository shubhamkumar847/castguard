# CASTGUARD Phase 6 Final Report — Runtime Reliability Decision Engine (`6.1–6.12`)

## A. Executive Summary

- **Implemented (`backend/runtime/` + `backend/app/`):** Complete modular runtime reliability decision engine spanning strict input quality validation (`6.1`), operational C1–C3 scope enforcement (`6.2`), SHA-256 artifact/schema/target/calibrator compatibility (`6.3`), Phase 4/5 LightGBM + calibration prediction bridge (`6.4`), versioned C4-gated threshold policy (`6.5`), `TRUST` (`"No elevated bust signal"`) / `CAUTION` / fail-closed `ABSTAIN` logic (`6.6–6.8`), centralized duplicate-free reason-code registry (`6.9`), provenance-grounded evidence & 5-section explanations (`6.10`), service-boundary global response invariants (`6.11`), and 21 targeted safety & FastAPI integration tests (`6.12`).
- **Verified:** `21/21` new Phase 6 safety tests + `111/111` existing Phase 0–5 tests = **`132 passed, 1 warning in 39.19s`**; `pip check` returned `0` broken dependencies; cold OpenAPI schema generation (`4` paths) and YAML config checks passed.
- **Limited / Blocked:** Scientific threshold policy (`C4`, `P6-THRESHOLD-POLICY`), multi-year IMD permissions (`C5`), and Phase 5 split/LightGBM configs (`P5-SPLIT-POLICY`, `P5-LGBM-CFG`) remain `OPEN` / `PROPOSED`. Default production endpoints fail closed safely to `ABSTAIN`. Advanced meteorological-regime OOD detection is `DEFERRED`.

## B. Sub-phase Completion Matrix

| Subphase | Implementation | Testing | Integration | Scientific Approval | Production Readiness | Primary Module & Report |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `6.1` Input Quality | `COMPLETE` | `PASSED (4/4)` | `INTEGRATED` | `ALIGNED_C1_C3` | `BLOCKED` *(gates)* | [`input_quality.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/validation/input_quality.py), [`PHASE_6_1_INPUT_QUALITY_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_1_INPUT_AND_COMPATIBILITY/PHASE_6_1_INPUT_QUALITY_REPORT.md) |
| `6.2` Supported Scope | `COMPLETE` | `PASSED (2/2)` | `INTEGRATED` | `ALIGNED_C1_C3` | `BLOCKED` (`C5` mask QA) | [`scope_validator.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/validation/scope_validator.py), [`PHASE_6_2_SCOPE_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_1_INPUT_AND_COMPATIBILITY/PHASE_6_2_SCOPE_REPORT.md) |
| `6.3` Compatibility | `COMPLETE` | `PASSED (3/3)` | `INTEGRATED` | `PROPOSED` | `BLOCKED` | [`compatibility.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/validation/compatibility.py), [`PHASE_6_3_COMPATIBILITY_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_1_INPUT_AND_COMPATIBILITY/PHASE_6_3_COMPATIBILITY_REPORT.md) |
| `6.4` Prediction & Calibration | `COMPLETE` | `PASSED (2/2)` | `INTEGRATED` | `PROPOSED` | `BLOCKED` | [`prediction_service.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/inference/prediction_service.py), [`PHASE_6_4_PREDICTION_CALIBRATION_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_2_PREDICTION_AND_DECISIONS/PHASE_6_4_PREDICTION_CALIBRATION_REPORT.md) |
| `6.5` Threshold Policy | `IMPLEMENTED_WITH_LIMITATIONS` | `PASSED (2/2)` | `INTEGRATED` | `BLOCKED` (`C4=OPEN`) | `BLOCKED` | [`threshold_policy.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/threshold_policy.py), [`PHASE_6_5_THRESHOLD_POLICY_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_2_PREDICTION_AND_DECISIONS/PHASE_6_5_THRESHOLD_POLICY_REPORT.md) |
| `6.6` TRUST State | `COMPLETE` | `PASSED` | `INTEGRATED` | `BLOCKED` (`C4=OPEN`) | `BLOCKED` | [`decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/decision_engine.py), [`PHASE_6_6_TRUST_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_2_PREDICTION_AND_DECISIONS/PHASE_6_6_TRUST_REPORT.md) |
| `6.7` CAUTION State | `COMPLETE` | `PASSED` | `INTEGRATED` | `BLOCKED` (`C4=OPEN`) | `BLOCKED` | [`decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/decision_engine.py), [`PHASE_6_7_CAUTION_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_2_PREDICTION_AND_DECISIONS/PHASE_6_7_CAUTION_REPORT.md) |
| `6.8` ABSTAIN State | `COMPLETE` | `PASSED` | `INTEGRATED` | `ACTIVE_SAFEGUARD` | `ACTIVE_FAIL_CLOSED` | [`decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/decision_engine.py), [`PHASE_6_8_ABSTAIN_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_2_PREDICTION_AND_DECISIONS/PHASE_6_8_ABSTAIN_REPORT.md) |
| `6.9` Reason Codes | `COMPLETE` | `PASSED (1/1)` | `INTEGRATED` | `ALIGNED_CONTRACT` | `ACTIVE` | [`reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/reason_codes.py), [`PHASE_6_9_REASON_CODES_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_3_EVIDENCE_AND_SAFETY/PHASE_6_9_REASON_CODES_REPORT.md) |
| `6.10` Evidence & Explanations | `COMPLETE` | `PASSED (2/2)` | `INTEGRATED` | `ALIGNED_CONTRACT` | `BLOCKED` *(gates)* | [`evidence_builder.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/evidence/evidence_builder.py), [`PHASE_6_10_EVIDENCE_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_3_EVIDENCE_AND_SAFETY/PHASE_6_10_EVIDENCE_REPORT.md) |
| `6.11` Response Invariants | `COMPLETE` | `PASSED (1/1)` | `INTEGRATED` | `ACTIVE_SAFEGUARD` | `ACTIVE_SAFEGUARD` | [`response_invariants.py`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_3_EVIDENCE_AND_SAFETY/PHASE_6_11_INVARIANTS_REPORT.md) |
| `6.12` Safety Tests | `COMPLETE` | `PASSED (2/2 E2E)` | `INTEGRATED` | `SYNTHETIC_ONLY` | `BLOCKED` (`C4`, `C5`) | [`engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/engine.py), [`PHASE_6_12_SAFETY_TESTS_REPORT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/PART_3_EVIDENCE_AND_SAFETY/PHASE_6_12_SAFETY_TESTS_REPORT.md) |

## C. Runtime Architecture

`Request` → `6.1 Input Quality (validate_runtime_input)` → `6.2 Supported Scope (validate_supported_scope)` → `6.3 Integrity & Compatibility (load_and_verify_runtime_bundle + check_runtime_compatibility)` → `6.4 Inference & Calibration (run_raw_model_prediction + apply_runtime_calibration)` → `6.5 Policy Check (validate_threshold_policy)` → `6.6–6.8 Decision (evaluate_reliability_decision)` → `6.9 Reason Codes` → `6.10 Evidence & Explanation` → `6.11 Global Response Invariants (enforce_response_invariants)` → Single API Endpoint (`POST /api/v1/reliability/score`).

## D. Decision-State Verification

- **`ABSTAIN`:** Verified always `state == "ABSTAIN"`, `abstained is True`, `p_bust is None` (`test_mandatory_abstain_never_exposes_probability`, `test_global_response_invariants_all_10_mandatory_checks`).
- **`TRUST` / `CAUTION`:** Verified always `abstained is False`, finite calibrated `p_bust` in `[0.0, 1.0]`, `"No elevated bust signal"` exact label on `TRUST`, explicit disclaimers, and rejection whenever calibration, compatibility, or policy approval is absent (`10/10` invariant checks passed).

## E. Threshold Policy

- `C4` remains `OPEN`; [`threshold_policy_default.yaml`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/configs/threshold_policy_default.yaml) stays `approval_status: "PROPOSED"`. Operational `TRUST`/`CAUTION` activation remains blocked until `C4` and `P6-THRESHOLD-POLICY` are approved on validation data only.

## F. Reason Codes & Evidence

- [`reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/reason_codes.py) registers canonical codes across all 15 categories with uniqueness guarantees, severity, triggers, and `requires_abstain` flags. [`evidence_builder.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/evidence/evidence_builder.py) & [`explanation_service.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/evidence/explanation_service.py) bind every scored statement strictly to validated features and model/calibrator receipts without inventing observations or causal claims.

## G. Testing & Regression

- Command: `.venv\Scripts\python.exe -m pytest backend/tests backend/model_training/tests -v` → **`132 passed, 1 warning in 39.19s`** (`21` new Phase 6 + `111` Phase 0–5; pre-existing `StarletteDeprecationWarning` on `TestClient`).

## H. Security & Compatibility

- Verified `pip check` (`0` broken), `.env` absent, secret-substring blocking in `response_invariants.py`, SHA-256 checksum & internal payload digest checks, `4.7_feature_schema_v1` `19` `model_input` predictor enforcement, and production rejection of `v0.1.0-synth` (`ARTIFACT_SYNTHETIC_IN_PROD`).

## I. Outstanding Blockers & K. Project Owner Decisions Required

- **Unresolved Blockers:** `C4` (`OPEN`), `C5` (`OPEN`), `P5-SPLIT-POLICY` (`PROPOSED`), `P5-LGBM-CFG` (`PROPOSED`), `P6-THRESHOLD-POLICY` (`PROPOSED`), `AUD-013` (`UNRESOLVED`). Advanced OOD stretch feature is `DEFERRED`.
- **Owner Sign-Off Needed Before Production:** Formal `C4` target & threshold $\tau$ decision, `C5` bulk IMD permissions, split/LightGBM config approvals, and validation-only runtime threshold policy freeze.

## J. Handoff Locations

- [`PHASE_6_HANDOFF_CONTRACT.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/handoff/PHASE_6_HANDOFF_CONTRACT.md)
- [`PHASE_6_HANDOFF_MANIFEST.json`](file:///D:/Jalpaiguri%20Hackathon/Brain/06_RUNTIME_RELIABILITY_ENGINE/handoff/PHASE_6_HANDOFF_MANIFEST.json)
