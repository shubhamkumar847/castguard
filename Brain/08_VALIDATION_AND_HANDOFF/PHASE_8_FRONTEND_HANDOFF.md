# CASTGUARD Phase 8.15 — Frontend Handoff & Integration Contract

**Schema Verification Source:** Live cold OpenAPI from [`main.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py), [`reliability.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/schemas/reliability.py), and [`common.py`](file:///D:/Jalpaiguri%20Hackathon/backend/app/schemas/common.py).  
**Companion Contract:** [PHASE_7_FRONTEND_API_HANDOFF.md](file:///D:/Jalpaiguri%20Hackathon/Brain/07_API_AND_SERVING/handoff/PHASE_7_FRONTEND_API_HANDOFF.md)

---

## 1. Base URL, Configuration & CORS
- Base URL variable (zero secrets): `CASTGUARD_API_BASE_URL` (local dev example: `http://127.0.0.1:8000`)
- CORS allowlist: `CASTGUARD_CORS_ORIGINS` (defaults `http://localhost:5173`, `http://127.0.0.1:5173`, `allow_credentials=False`).
- **Authentication (`AUTH-CTRL`):** **Absent / Not Implemented.** Do not expose restricted case IDs on public networks.

## 2. `POST /api/v1/reliability/score` Request & Response Schemas
- **Request (`CaseReplayScoreRequest`):**
  ```json
  {
    "case_id": "CASE-EXAMPLE-001",
    "expected_feature_schema_version": "4.7_feature_schema_v1"
  }
  ```
- **Invalid Request Example (rejected with HTTP `422`):**
  ```json
  { "case_id": "../secret_path", "y_bust": 1 }
  ```
  Response (`422 VALIDATION_ERROR`):
  ```json
  {
    "status": "error",
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "correlation_id": "<cid>",
    "details": [{"code": "string_pattern_mismatch", "message": "...", "field": "body.case_id"}]
  }
  ```
- **Unknown Case Example (HTTP `404`):**
  ```json
  {
    "status": "error",
    "code": "CASE_NOT_FOUND",
    "message": "Requested replay case identifier was not found in the trusted repository.",
    "correlation_id": "<cid>",
    "details": []
  }
  ```
- **Malformed JSON Example (HTTP `400`):** `{"status": "error", "code": "MALFORMED_JSON", ...}`
- **Service Unavailable Example (HTTP `503`):** `{"status": "error", "code": "CASE_REPOSITORY_UNAVAILABLE", ...}`

## 3. Decision State Labels, Probabilities & UI Rules
| State | `abstained` | `p_bust` | UI Label | Mandatory Frontend Rules |
| :--- | :--- | :--- | :--- | :--- |
| **`TRUST`** | `false` | Finite float in `[0, 1]` | `"No elevated bust signal"` | Display only when `state === "TRUST"`. Never claim guaranteed forecast accuracy or flood safety. |
| **`CAUTION`** | `false` | Finite float in `[0, 1]` | `"Elevated bust signal"` | Clarify elevated forecast-error bust risk only — NOT an official flood or weather warning. |
| **`ABSTAIN`** | `true` | **`null`** | `"ABSTAIN — Insufficient or unapproved evidence"` | **NEVER render `null` probability as `0%` or `"low risk"`.** Display `reason_codes` clearly. |

## 4. Reason Codes, Evidence & Provenance Fields
- **Reason-Code Catalog:** Consume stable identifiers from [`reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/reason_codes.py) (`INPUT_*`, `TIMESTAMP_*`, `UNIT_*`, `ENSEMBLE_*`, `SCOPE_*`, `SCHEMA_*`, `MODEL_*`, `TARGET_*`, `CALIBRATOR_*`, `ARTIFACT_*`, `POLICY_*`, `PREDICTION_*`, `EVIDENCE_*`, `DECISION_*`, `SYSTEM_*`).
- **Evidence (`evidence[]`):** Render each `EvidenceItem` (`evidence_id`, `category`, `source_field`, `observed_value`, `unit`, `timestamp_utc`, `validation_status`, `interpretation`, `provenance_ref`). Do not fabricate missing items.
- **Provenance (`provenance`):** Read `orchestrator_version`, `software_version`, `source.*`, `processing.*`, `model.*`, and `decision.*` (`policy_approval_status`, `is_synthetic_non_production`, `advanced_ood_status="DEFERRED"`).

## 5. Health/Readiness & UI Loading States
- Poll `GET /api/v1/health` for liveness and `GET /api/v1/reliability/readiness` for scoring gate status (`scoring_ready`, `c4_approved`, `c5_approved`, `threshold_policy`).
- **UI States:**
  - `Loading`: Spinner while request in flight; do not render prior case's score.
  - `Not Ready` (`scoring_ready === false`): Show persistent governance notice banner explaining scoring operates fail-closed in `ABSTAIN` mode.
  - `Success`: Render according to `TRUST` / `CAUTION` / `ABSTAIN` table above.
  - `Error` (`4xx`/`5xx`): Render clean error banner with `code` + `correlation_id`; NEVER convert API errors into `TRUST`, `CAUTION`, or `0%`.
