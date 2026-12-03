# CASTGUARD Phase 7 — Formal Backend Serving Handoff Contract

**Handoff Version:** `phase7_handoff_v1`  
**Manifest:** [`PHASE_7_HANDOFF_MANIFEST.json`](file:///D:/Jalpaiguri%20Hackathon/Brain/07_API_AND_SERVING/handoff/PHASE_7_HANDOFF_MANIFEST.json)  
**Frontend Contract:** [`PHASE_7_FRONTEND_API_HANDOFF.md`](file:///D:/Jalpaiguri%20Hackathon/Brain/07_API_AND_SERVING/handoff/PHASE_7_FRONTEND_API_HANDOFF.md)

## Downstream Guarantees & Boundaries

1. Single consolidated scoring API (`POST /api/v1/reliability/score`), component readiness (`GET /api/v1/reliability/readiness`), scientific contract metadata (`GET /api/v1/metadata/contract`), and liveness (`GET /api/v1/health`).
2. `TrustedCaseRepository` guarantees zero verification-label (`obs_imd_mm`, `y_bust`) leakage into scoring calls.
3. Production deployment & scored `TRUST`/`CAUTION` activation remain **BLOCKED** pending Owner approval of `C4`, `C5`, `P5-SPLIT-POLICY`, `P5-LGBM-CFG`, `P6-THRESHOLD-POLICY`, and `AUTH-CTRL` access controls.
