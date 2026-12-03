# CASTGUARD Phase 7.12 — Frontend API Integration & Safety Handoff Contract

**Contract Status:** Framework-neutral HTTP/JSON integration contract (no frontend codebase exists in the repository).  
**Production Scoring Status:** Currently **`not_ready` / fail-closed `ABSTAIN`** while `C4`, `C5`, `P5-SPLIT-POLICY`, `P5-LGBM-CFG`, and `P6-THRESHOLD-POLICY` await Project Owner sign-off.

---

## 1. API Base URL & Versioning

- **Local Development Base URL:** `http://127.0.0.1:8000` (configurable via frontend environment variable, e.g., `VITE_CASTGUARD_API_BASE_URL` or `CASTGUARD_API_BASE_URL` — never hardcode production URLs or secrets).
- **API Prefix:** `/api/v1` (controlled by `CASTGUARD_API_V1_PREFIX`).
- **Schema Versions:** `feature_schema_version: "4.7_feature_schema_v1"`; OpenAPI spec exposed live at `GET /openapi.json`.

## 2. Primary Endpoints & HTTP Methods

| Purpose | Method & Path | Content-Type |
| :--- | :--- | :--- |
| Liveness probe | `GET /api/v1/health` | `application/json` |
| Readiness & gate status | `GET /api/v1/reliability/readiness` | `application/json` |
| Scientific contract metadata | `GET /api/v1/metadata/contract` | `application/json` |
| Evaluate forecast reliability | `POST /api/v1/reliability/score` | `application/json` |

## 3. Request Contract (`POST /api/v1/reliability/score`)

### Preferred Phase 7 Trusted Case Replay Request (`CaseReplayScoreRequest`)
```json
{
  "case_id": "CASE-EXAMPLE-001",
  "expected_feature_schema_version": "4.7_feature_schema_v1"
}
```
*Rules:* `case_id` must match `^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$`. Client payloads CANNOT pass artifact paths, custom thresholds, or verification labels. Legacy inline payloads (`ReliabilityScoreRequest`) remain backward compatible.

## 4. Response Examples

### A. Default Fail-Closed `ABSTAIN` (`200 OK` while `C4=OPEN`)
```json
{
  "status": "success",
  "case_id": "CASE-EXAMPLE-001",
  "decision": "ABSTAIN",
  "state": "ABSTAIN",
  "abstained": true,
  "p_bust": null,
  "label": "ABSTAIN — Insufficient or unapproved evidence",
  "target_id": null,
  "reason_codes": ["ARTIFACT_MISSING", "POLICY_NOT_APPROVED"],
  "evidence": [
    {
      "evidence_id": "EV-INP-001",
      "category": "direct_input_fact",
      "source_field": "member_precip_mm",
      "validation_status": "VALIDATED"
    }
  ],
  "provenance": {
    "orchestrator_version": "7.7_reliability_orchestrator_v1",
    "decision": {
      "policy_approval_status": "PROPOSED",
      "advanced_ood_status": "DEFERRED"
    }
  }
}
```

### B. Scored `TRUST` Contract Semantics *(Enabled ONLY after C4/C5 & Policy Approval)*
```json
{
  "status": "success",
  "state": "TRUST",
  "abstained": false,
  "p_bust": 0.12,
  "label": "No elevated bust signal",
  "reason_codes": ["DECISION_NO_ELEVATED_BUST_SIGNAL"]
}
```

## 5. Error Response Envelopes

| HTTP Status | `code` | Meaning & UI Handling |
| :--- | :--- | :--- |
| `400` | `MALFORMED_JSON` | Invalid JSON syntax; show request formatting error |
| `404` | `CASE_NOT_FOUND` | Unknown `case_id`; prompt user to select a registered case |
| `422` | `VALIDATION_ERROR` / `INVALID_CASE_ID` | Invalid schema or unsafe ID characters |
| `503` | `CASE_REPOSITORY_UNAVAILABLE` / `ARTIFACT_DEPENDENCY_UNAVAILABLE` | Verified store/artifacts unavailable; disable scored interpretation |
| `500` | `INTERNAL_SERVER_ERROR` | Safe generic failure with `correlation_id` for support logs |

Every error includes `status: "error"`, `code`, `message`, `correlation_id`, and `X-Correlation-ID` response header.

## 6. State Meanings, Reason Codes & Non-Negotiable Frontend Safety Rules

1. Render `TRUST` **ONLY** when `state === "TRUST" && abstained === false && p_bust !== null`, displaying exact wording **`"No elevated bust signal"`**.
2. Render `CAUTION` **ONLY** when `state === "CAUTION" && abstained === false && p_bust !== null`, clearly framing it as **elevated forecast-error bust risk — NOT an official flood or weather warning**.
3. Render `ABSTAIN` (`abstained === true`, `p_bust === null`) distinctly as **Insufficient Supported Evidence / Evaluation Blocked** — **NEVER render `null` probability as `0%` or `"low risk"`**.
4. Inspect `reason_codes` programmatically (`POLICY_NOT_APPROVED`, `SCOPE_*`, `ARTIFACT_*`, `INPUT_*`, `DECISION_*`) instead of parsing prose explanations.
5. Poll `GET /api/v1/reliability/readiness` cleanly on boot: display banner when `scoring_ready === false` (`status: "not_ready"`). Never show a success/trusted forecast indicator for an API error (`4xx`/`5xx`).
6. Render `limitations[]` and `provenance` badges (`is_synthetic_non_production`, `model_version`, `calibrator_version`, `policy_version`, `case_id`).

## 7. Operational Configuration, CORS & Auth

- **CORS (`CASTGUARD_CORS_ORIGINS`):** Defaults to `["http://localhost:5173", "http://127.0.0.1:5173"]` with `allow_credentials=False`, methods `GET, POST, OPTIONS`, headers `Authorization, Content-Type, X-Correlation-ID`.
- **Frontend Environment Variables (Zero Secrets):** API base URL variable only (`CASTGUARD_API_BASE_URL` or framework equivalent). Never store server tokens or IMD paths in frontend code.
- **Authentication Current Status (`AUTH-CTRL`):** **Absent / Not Implemented**. Public deployment over restricted or internal cases remains `BLOCKED` until authentication/RBAC & `C5` clearances are completed.
