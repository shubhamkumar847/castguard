# CASTGUARD — Phase 2 Architecture Report

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Date:** `2026-12-02`  
**Architectural Status:** Phase 1 HTTP Foundation Verified Live; Phase 2 Decoupled Blueprint Complete; Phase 3+ Scoring & Data Planes Unimplemented (`NOT AUTHORIZED`).

---

## 1. Architectural Separation Summary

CASTGUARD enforces strict compile/runtime isolation between:
- **Plane A (`backend/model_training/` — Offline Verification, Labeling & Training):** Owns GEFSv12 `eccodes` decoding, IMD verification netCDF access, offline binary bust labeling ($t > \tau_{\text{end}}$ using frozen `C4` $\tau$), chronological splitters ($\ge 9$-day purge gap), LightGBM training, post-hoc calibration, and OOD density fitting. Recommends transitioning from per-cell CSV (`~180 GB` multi-year projection, `AUD-012`) to event-partitioned Parquet/Zarr.
- **Plane B (`backend/app/` — Runtime Causal Backend):** Exposes **Phase 1 implemented HTTP skeleton** ([main.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py), [config.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/config.py), [logging.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/logging.py), [exceptions.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/exceptions.py), [redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/utils/redaction.py), [common.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/schemas/common.py), [health.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/api/routes/health.py)) and defines **Phase 3 planned ports** (`CausalFeatureBuilder`, `ModelScorerPort`, `ReliabilityDecisionEngine`, `/api/v1/replay/evaluate`, `/api/v1/metadata/contract`) with **zero runtime access** to verification observations `O_d`.

---

## 2. Visual Architecture Diagrams (`docs/architecture/`)

1. [CASTGUARD_MVP_SYSTEM_ARCHITECTURE.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/architecture/CASTGUARD_MVP_SYSTEM_ARCHITECTURE.md) — Two-plane isolation showing exact Phase 1 implemented modules vs planned Phase 3+ components.
2. [CASTGUARD_DATA_FLOW.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/architecture/CASTGUARD_DATA_FLOW.md) — End-to-end flow from `.grib2`/`.nc` SHA-256 ingress, quantization audit, and `AUD-012` Parquet/Zarr store to redacted API JSON output.
3. [CASTGUARD_ISSUE_TIME_CAUSALITY.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/architecture/CASTGUARD_ISSUE_TIME_CAUSALITY.md) — Sequence diagram proving `t <= t0` inference inputs vs forbidden `+3h` IMD Day-$D$ overlap and purged chronological evaluation folds.

---

## 3. Verified Phase 1 Baseline Check

As verified in [PHASE_1_TEST_REPORT.md](file:///D:/Jalpaiguri%20Hackathon/Brain/01_PROJECT_FOUNDATION/PHASE_1/reports/PHASE_1_TEST_REPORT.md) and [PHASE_1_FINAL_SUMMARY.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_1_FINAL_SUMMARY.json):
- Only `GET /api/v1/health` exists in `/openapi.json` (`HTTP 200` live on Uvicorn).
- All schemas enforce `ConfigDict(extra="forbid")`, all errors sanitize tracebacks via `ErrorResponse`, and all logs redact inline tokens/credentials via `SensitiveDataFilter`.
