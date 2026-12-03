# CASTGUARD — Subphase 3.10 Report: Runtime Reliability Scoring Service

**Subphase ID:** `3.10`  
**Honest Completion Status:** **`IMPLEMENTED_WITH_LIMITATIONS` (Service & Fail-Closed `ABSTAIN` Verified; Calibrated Production Scoring `BLOCKED` on `C4`/`C5`)**  
**Why Not Marked Full Production `DONE`:** Runtime HTTP service, causal validation, readiness reporting, and fail-closed `ABSTAIN` behavior are fully implemented and tested, while serving live calibrated `P(BUST)` scores awaits Owner-approved `C4`/`C5` trained & calibrated artifacts (`3.7`–`3.9`).

---

## 1. Implemented Backend Integration

- **Configuration:** [config.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/config.py) (`model_artifact_path`, `calibration_artifact_path`, `c4_approved=False`, `c5_approved=False`)
- **Pydantic Contracts:** [reliability.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/schemas/reliability.py) (`ReliabilityScoreRequest` with `extra="forbid"`, `0.25°` India grid snapping, `C1`/`C2`/`C3` & `t <= t0` causality checks; `ReliabilityScoreResponse`, `ReliabilityReadinessResponse`, `ContractMetadataResponse`)
- **Service Layer:** [reliability_service.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/services/reliability_service.py) (`RuntimeArtifactState`, `load_runtime_artifacts`, `score_reliability`, `build_readiness_status`, `build_contract_metadata`)
- **FastAPI Routes:** [reliability.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/reliability.py), mounted via [routes/\_\_init\_\_.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/__init__.py) and [main.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py):
  - `POST /api/v1/reliability/score`
  - `GET /api/v1/reliability/readiness`
  - `GET /api/v1/metadata/contract`
  - Existing `GET /api/v1/health` (`1.8`) completely preserved.

---

## 2. Safety & Fail-Closed Guarantees

- **Default Behavior (`C4`/`C5` Open or Missing/Corrupt Artifacts):** Returns `HTTP 200` with `decision="ABSTAIN"`, `p_bust=None`, `calibrated=False`, `abstain_reason`, and `safety_notice` (`P(BUST)` is NOT flood probability).
- **Approved `TRUST` Wording:** Exact string `"NO ELEVATED BUST SIGNAL"` (never claims any location is safe or flood-free).
- **Tamper Resilience:** Corrupt artifacts fail SHA-256 checks on startup cleanly and fall back to fail-closed `ABSTAIN`.

---

## 3. Verification Evidence

- **Test Suite:** [test_runtime_scoring_api.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_runtime_scoring_api.py) + preserved Phase 1 HTTP tests (`test_app_health_and_security.py`).
