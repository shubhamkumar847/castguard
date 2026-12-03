# CASTGUARD — MVP System Architecture

**Date:** `2026-12-02`  
**Phase Status:** Phase 1 HTTP Foundation Implemented; Phase 2 Architecture Approved Blueprint; Phase 3+ Modules Planned Only (`NOT AUTHORIZED`).

---

## High-Level Two-Plane System Architecture

```mermaid
flowchart TB
    subgraph EXT["External Upstream Data Sources (Read-Only)"]
        GEFS["NOAA GEFSv12 Archive (AWS NODD GRIB2 + .idx)"]
        IMD["IMD 0.25 deg Daily Rainfall NetCDF (CRS Pune)"]
        HYB["Optional C3 Hybrid: Authoritative Basin Polygons / NASA GPM IMERG"]
    end

    subgraph PLANE_A["Plane A: Offline Verification, Target & Training Pipeline (Phase 0 Verified -> Phase 3 Planned)"]
        A1["Manifest & SHA-256 Verifier (access_manifest.json Pattern)"]
        A2["GEFSv12 eccodes Decoder & 03Z-03Z De-Accumulator (-0.15 mm Clamp)"]
        A3["IMD Spatial Mask & Exact 0.25 deg Registration (4,964 Mainland Cells)"]
        A4["Parquet / Zarr Partition Store (AUD-012 Design — Planned)"]
        A5["Offline Bust Target Joiner (Applies Frozen C4 tau — Strictly t > t_end)"]
        A6["Chronological Splitter (>= 9-Day Purge Gap) + LightGBM + Calibrator + OOD Fit (Planned)"]
        REG["Versioned Model & Calibrator Registry (SHA-256 Verified Bundle — Planned)"]
    end

    subgraph PLANE_B["Plane B: Backend Inference & Replay API Layer (Phase 1 Implemented -> Phase 3 Planned Endpoints)"]
        subgraph P1_IMPL["Implemented in Phase 1 (backend/app)"]
            CFG["Settings & SecretStr Guard (core/config.py)"]
            LOG["RedactingJsonFormatter & Correlation ID (core/logging.py + utils/redaction.py)"]
            API_MAIN["FastAPI create_app + Scoped CORS + Safe Exception Handlers (main.py + exceptions.py)"]
            HEALTH["GET /api/v1/health (api/routes/health.py + services/health_service.py)"]
        end
        subgraph P3_PLAN["Planned Phase 3+ Causal Scoring Modules (NOT Implemented)"]
            CAUSAL["Causal t0 Feature Preparation Boundary (Zero Obs Access)"]
            SCORER["Calibrated P(BUST) Scorer & OOD Gate Port"]
            DECIDE["Tri-State Engine: TRUST (NO ELEVATED BUST SIGNAL) / CAUTION / ABSTAIN"]
            REPLAY_API["Future Replay Endpoints: /api/v1/replay/* & /api/v1/metadata/contract"]
        end
    end

    GEFS --> A1 --> A2 --> A4
    IMD --> A1 --> A3 --> A4
    HYB -.->|"If C3 = Option B/C"| A3
    A4 --> A5 --> A6 --> REG

    A2 -.->|"Strictly t <= t0 Predictors Only"| CAUSAL
    REG -->|"Frozen Calibrated Bundle"| SCORER
    CAUSAL --> SCORER --> DECIDE --> REPLAY_API

    CFG --> API_MAIN
    LOG --> API_MAIN
    API_MAIN --> HEALTH
    API_MAIN -.->|"Future Phase 3 Wiring"| REPLAY_API
```

---

## Strict Architectural Separation Rules

1. **Plane A vs. Plane B Isolation:** Only frozen, checksum-verified model artifacts (`REG`) and strictly causal `t <= t0` predictor slices ever enter Plane B. Verification observations (`O_d`) and binary bust labels (`Y`) remain strictly locked inside Plane A.
2. **Existing Code Reality Check:** Only `P1_IMPL` modules exist in [backend/app/](file:///D:/Jalpaiguri%20Hackathon/backend/app/main.py) and `A1–A3` verification prototypes exist in [backend/model_training/scripts/](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/scripts/generate_matched_samples.py); all `P3_PLAN` and `A4–A6`/`REG` blocks remain unplanned stubs/blueprints pending `C1–C5` decisions and Phase 3 authorization.
