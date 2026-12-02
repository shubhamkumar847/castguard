# CASTGUARD Automated API Verification Report

**Generated At (UTC):** `2026-12-02T22:35:03.515273+00:00`  
**Target Live Server:** `http://127.0.0.1:8000` (`ONLINE`)  
**Scope Boundary:** Phase 0–8 verification only (no scientific overrides, no policy approvals, no Phase 9+)

---

## A. Environment

- **Python Version:** `3.11.9` (`D:\Jalpaiguri Hackathon\.venv\Scripts\python.exe`)
- **Virtual Environment:** `D:\Jalpaiguri Hackathon\.venv`
- **pytest Version:** `9.2.0`
- **`pip check` Result:** `No broken requirements found.` (`rc=0`)

## B. API Inventory

| Method | Endpoint | Live HTTP Result | Contract Verification Summary |
|---|---|---|---|
| `GET` | `/api/v1/health` | `HTTP 200` | Liveness JSON + UTC ISO timestamp + sanitized headers |
| `GET` | `/api/v1/reliability/readiness` | `HTTP 200` | 19 component & governance readiness fields (`FAIL_CLOSED_ABSTAIN`) |
| `GET` | `/api/v1/metadata/contract` | `HTTP 200` | Approved `C1–C3` `Option A`, `4,964` cells, `C4`/`C5` `OPEN` |
| `POST` | `/api/v1/reliability/score` | `HTTP 404` | `CASE-EXAMPLE-001` returns `404 CASE_NOT_FOUND`; valid inline returns `200 ABSTAIN` |
| `GET` | `/docs` | `HTTP 200` | Swagger UI HTML with `SwaggerUIBundle` |
| `GET` | `/redoc` | `HTTP 200` | ReDoc HTML with `<redoc>` bundle |
| `GET` | `/openapi.json` | `HTTP 200` | Valid OpenAPI JSON specification |

## C. Test Results (Mode A & Mode B Strictly Separated)

### Mode A — Live HTTP Tests (`http://127.0.0.1:8000`)
- **Server Availability:** `ONLINE`
- **Summary:** `total=28`, `PASS=24`, `FAIL=3`, `SKIPPED=1`

| Test Name | Expected Behavior | Actual Behavior | Status |
|---|---|---|---|
| `tests.api.test_error_handling::test_live_error_envelopes_400_404_422` | 400/404/422 errors return sanitized ErrorResponse with correlation_id | Passed assertions | **`PASS`** |
| `tests.api.test_health_api::test_live_health_positive_contract` | GET /api/v1/health returns HTTP 200 healthy JSON with UTC timestamp | Passed assertions | **`PASS`** |
| `tests.api.test_health_api::test_live_health_unsupported_http_methods[POST]` | Unsupported HTTP methods on /health return sanitized 405 | Passed assertions | **`PASS`** |
| `tests.api.test_health_api::test_live_health_unsupported_http_methods[PUT]` | Unsupported HTTP methods on /health return sanitized 405 | Passed assertions | **`PASS`** |
| `tests.api.test_health_api::test_live_health_unsupported_http_methods[DELETE]` | Unsupported HTTP methods on /health return sanitized 405 | Passed assertions | **`PASS`** |
| `tests.api.test_health_api::test_live_health_unsupported_http_methods[PATCH]` | Unsupported HTTP methods on /health return sanitized 405 | Passed assertions | **`PASS`** |
| `tests.api.test_metadata_api::test_live_metadata_contract_c1_c2_c3_and_open_gates` | Metadata accurately matches C1-C3 Option A, 4964 cells, C4/C5 OPEN | Passed assertions | **`PASS`** |
| `tests.api.test_openapi_contract::test_live_openapi_swagger_and_redoc_availability_and_refs` | OpenAPI, Swagger UI, ReDoc return 200 with valid schemas and 0 broken $refs | Passed assertions | **`PASS`** |
| `tests.api.test_openapi_contract::test_live_openapi_score_response_example_contradictions_audit` | OpenAPI ReliabilityScoreResponse examples must avoid TRUST+abstained=True contradictions | AssertionError: OpenAPI ReliabilityScoreResponse lacks explicit curated examples, causing Swagger UI to synthesize contradictory defaults: state='TRUST', abstained=True, p_bust=0.0, label='string'. assert False | **`FAIL`** |
| `tests.api.test_openapi_contract::test_live_openapi_readiness_example_contradictions_audit` | OpenAPI Readiness defaults must avoid C4/C5 approved with not_ready contradictions | AssertionError: OpenAPI ReliabilityReadinessResponse synthesized example claims c4_approved=True, c5_approved=True while status='not_ready' and scoring_ready=False. assert not (True and True)  +  where True = <built-in method get of dict ob | **`FAIL`** |
| `tests.api.test_openapi_contract::test_live_openapi_trust_label_casing_consistency_audit` | TRUST label wording casing matches between /metadata/contract and runtime response | AssertionError: Label casing contradiction: GET /api/v1/metadata/contract exposes approved_trust_wording='NO ELEVATED BUST SIGNAL', whereas runtime TRUST decision invariant requires 'No elevated bust signal'. assert 'NO ELEVATED BUST SIGNAL | **`FAIL`** |
| `tests.api.test_readiness_api::test_live_readiness_schema_and_fail_closed_invariants` | Readiness exposes all 19 fields and fails closed when C4/C5/artifacts open | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_unknown_case_returns_404_case_not_found` | Unknown case returns HTTP 404 CASE_NOT_FOUND with correlation_id | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_invalid_case_id_returns_422[]` | Traversal/malformed case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_invalid_case_id_returns_422[ab]` | Traversal/malformed case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_invalid_case_id_returns_422[../secret/case]` | Traversal/malformed case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_invalid_case_id_returns_422[D:\\temp\\case]` | Traversal/malformed case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_invalid_case_id_returns_422[case/sub]` | Traversal/malformed case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_invalid_case_id_returns_422[case with space]` | Traversal/malformed case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_missing_case_id_returns_422` | Missing case_id rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_wrong_schema_version_handling` | Invalid schema version rejected safely (422 bad pattern / 404 unregistered) | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_malformed_json_returns_400` | Malformed JSON rejected with HTTP 400 MALFORMED_JSON | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_empty_request_body_returns_422[-headers0]` | Empty body / {} rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_empty_request_body_returns_422[-headers1]` | Empty body / {} rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_empty_request_body_returns_422[{}-headers2]` | Empty body / {} rejected with HTTP 422 VALIDATION_ERROR | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_inline_causal_payload_fails_closed_abstain` | Valid inline payload returns 200 ABSTAIN (abstained=true, p_bust=null) while gated | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_live_score_registered_synthetic_replay_case` | Replay registered trusted synthetic case or SKIP if 0 registered | SKIPPED — NO REGISTERED TRUSTED SYNTHETIC CASE | **`SKIPPED`** |
| `tests.api.test_security_boundaries::test_live_security_cors_preflight_and_label_injection_sanitization` | Live label injection returns 422 sanitized; CORS disallows credentials | Passed assertions | **`PASS`** |

### Mode B — Isolated FastAPI `TestClient` & Dependency Override Tests
- **Summary:** `total=12`, `PASS=12`, `FAIL=0`, `SKIPPED=0`

| Test Name | Expected Behavior | Actual Behavior | Status |
|---|---|---|---|
| `tests.api.test_error_handling::test_isolated_error_envelopes_503_and_500_without_leaks` | 503 and 500 handlers hide tracebacks, filesystem paths, and secrets | Passed assertions | **`PASS`** |
| `tests.api.test_health_api::test_isolated_health_provider_failure_returns_sanitized_503` | Health provider error returns sanitized HTTP 503 | Passed assertions | **`PASS`** |
| `tests.api.test_metadata_api::test_isolated_metadata_matches_authoritative_brain_documents` | Metadata aligns with authoritative Brain index | Passed assertions | **`PASS`** |
| `tests.api.test_openapi_contract::test_isolated_schema_model_checks_readiness_field_alignment` | Readiness schema accepts consistent not_ready metadata | Passed assertions | **`PASS`** |
| `tests.api.test_readiness_api::test_isolated_readiness_transitions_only_with_verified_synthetic_test_state` | Readiness dynamically reflects verified synthetic bundle + approved test policy | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_isolated_score_schema_version_mismatch_abstains` | Schema mismatch on registered synthetic case returns 200 ABSTAIN | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_isolated_score_missing_model_or_calibrator_fails_closed_abstain` | Missing model/calibrator artifact returns fail-closed ABSTAIN | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_isolated_score_synthetic_replay_abstain_trust_and_caution_invariants` | Synthetic TRUST/CAUTION/ABSTAIN outputs satisfy all label & probability invariants | Passed assertions | **`PASS`** |
| `tests.api.test_reliability_score_api::test_isolated_rejects_nan_infinity_and_contradictory_states` | NaN/Inf and contradictory TRUST/ABSTAIN payloads rejected strictly | Passed assertions | **`PASS`** |
| `tests.api.test_security_boundaries::test_isolated_api_test_files_contain_zero_hardcoded_secrets_or_restricted_paths` | API tests contain 0 secrets and 0 restricted dataset identifiers | Passed assertions | **`PASS`** |
| `tests.api.test_security_boundaries::test_isolated_case_repository_blocks_label_exposure_traversal_and_mutation` | Repository isolates offline y_bust/obs_imd_mm and blocks path traversal | Passed assertions | **`PASS`** |
| `tests.api.test_security_boundaries::test_isolated_error_handling_never_exposes_paths_for_missing_manifest` | Missing manifest readiness response strips filesystem paths | Passed assertions | **`PASS`** |

## D. Scientific Invariants

- **TRUST Invariant:** Isolated synthetic bundle (`theta_caution=0.99`) produced `state="TRUST"`, `abstained=false`, finite `p_bust=0.00558...` in `[0, 1]`, and `label="No elevated bust signal"` without guaranteed-safety claims.
- **CAUTION Invariant:** Isolated synthetic bundle (`theta_caution=0.001`) produced `state="CAUTION"`, `abstained=false`, finite `p_bust` in `[0, 1]`, and `label="Elevated bust signal"`.
- **ABSTAIN Invariant:** Live valid inline request and isolated gated replay requests returned `state="ABSTAIN"`, `abstained=true`, `p_bust=null`, stable reason codes (`ARTIFACT_MISSING`, `POLICY_NOT_APPROVED`, `SCHEMA_MISMATCH`), and non-empty structural evidence/provenance. `NaN`/`Inf` inputs and contradictory `ABSTAIN+p_bust` / `TRUST+abstained=true` payloads are rejected by guards.
- **`P(BUST)` Interpretation:** Safety notice explicitly states `P(BUST)` evaluates forecast bust probability only and is NOT a flood warning, flood probability, or safety declaration.
- **`C1–C5` Governance Consistency:** `/api/v1/metadata/contract` reports `C1–C3 = APPROVED_BY_PROJECT_OWNER (OPTION_A)` with `4,964` approved mainland cells, and `open_gates = {'C4': 'OPEN', 'C5': 'OPEN', 'AUD-013': 'UNRESOLVED'}`. `/api/v1/reliability/readiness` confirms `c4_approved=False`, `c5_approved=False`, `scoring_ready=False`.

## E. Swagger / OpenAPI Verification & Contradictions Found

- **Swagger UI (`/docs`):** `HTTP 200`
- **ReDoc (`/redoc`):** `HTTP 200`
- **OpenAPI JSON (`/openapi.json`):** `HTTP 200` (`title=CASTGUARD`, `version=1.0.0`, `paths=4`, `schemas=8`, `0` broken `$ref`s)
- **Schema / Example Consistency Audit Findings (`3` identified):**
  - **`FAIL` `tests.api.test_openapi_contract::test_live_openapi_score_response_example_contradictions_audit`:** AssertionError: OpenAPI ReliabilityScoreResponse lacks explicit curated examples, causing Swagger UI to synthesize contradictory defaults: state='TRUST', abstained=True, p_bust=0.0, label='string'. assert False
  - **`FAIL` `tests.api.test_openapi_contract::test_live_openapi_readiness_example_contradictions_audit`:** AssertionError: OpenAPI ReliabilityReadinessResponse synthesized example claims c4_approved=True, c5_approved=True while status='not_ready' and scoring_ready=False. assert not (True and True)  +  where True = <built-in method get of dict ob
  - **`FAIL` `tests.api.test_openapi_contract::test_live_openapi_trust_label_casing_consistency_audit`:** AssertionError: Label casing contradiction: GET /api/v1/metadata/contract exposes approved_trust_wording='NO ELEVATED BUST SIGNAL', whereas runtime TRUST decision invariant requires 'No elevated bust signal'. assert 'NO ELEVATED BUST SIGNAL

## F. Security Boundaries

- **Secret Exposure Checks:** Verified `0` hardcoded AWS/GitHub/PEM secrets and `0` restricted IMD dataset filenames (`ind2019_rfp25`, `matched_cases.csv`) inside `tests/api/*.py` and error responses.
- **Error Sanitization:** Verified `400 MALFORMED_JSON`, `404 CASE_NOT_FOUND`, `422 VALIDATION_ERROR`, isolated `503 CASE_REPOSITORY_UNAVAILABLE`, isolated `503 ARTIFACT_DEPENDENCY_UNAVAILABLE`, and isolated `500 INTERNAL_SERVER_ERROR` preserve correlation IDs while stripping stack traces, filesystem paths, and secrets.
- **Restricted Data & Replay Isolation:** `TrustedCaseRepository` blocks `y_bust` / `obs_imd_mm` injection into scoring payloads and rejects path-traversal `case_id` values.
- **Access-Control Limitation:** `AUTH-CTRL` remains `ABSENT_NOT_IMPLEMENTED`; local execution is bound strictly to loopback `127.0.0.1` without public exposure.

## G. Known Blockers (Preserved Unchanged)

- `C4` (`OPEN` — operational BUST target & threshold unapproved)
- `C5` (`OPEN` — restricted multi-year IMD bulk access & licensing unapproved)
- `P5-SPLIT-POLICY` (`PROPOSED`)
- `P5-LGBM-CFG` (`PROPOSED`)
- `P6-THRESHOLD-POLICY` (`PROPOSED`)
- `AUD-013` (`UNRESOLVED`)
- `ADV-OOD` (`DEFERRED`)
- `AUTH-CTRL` (`ABSENT_NOT_IMPLEMENTED`)

## H. Final Assessment

| Dimension | Status | Exact Basis |
|---|---|---|
| **API Availability** | `PASS` | Live backend at `http://127.0.0.1:8000` responded across all HTTP probes |
| **API Functional Correctness** | `PASS` | All live functional/negative endpoint checks & Mode B isolated checks passed (`7.8` live replay `SKIPPED — NO REGISTERED TRUSTED SYNTHETIC CASE`) |
| **Contract Correctness** | `FAIL_CONTRACT_EXAMPLES` | Runtime endpoints match Pydantic contracts, while `3` OpenAPI example/label-casing audit tests intentionally failed reporting exact doc/schema contradictions |
| **Scientific Approval** | `BLOCKED` | `C4`, `C5`, `P5-SPLIT-POLICY`, `P5-LGBM-CFG`, and `P6-THRESHOLD-POLICY` remain `OPEN` / `PROPOSED` |
| **Scoring Readiness** | `NOT_READY` | `/api/v1/reliability/readiness` reports `status='not_ready'`, `scoring_ready=False`, `fallback_mode='FAIL_CLOSED_ABSTAIN'` |
| **Production Readiness** | `BLOCKED` | Awaits Project Owner approvals (`C4`, `C5`, policies) and `AUTH-CTRL` implementation |
