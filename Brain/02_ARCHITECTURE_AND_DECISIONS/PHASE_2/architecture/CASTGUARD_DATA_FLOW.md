# CASTGUARD — End-to-End Data Flow

**Date:** `2026-12-02`  
**Scope:** Reconciles Phase 0 verified sample flow with Phase 2 designed multi-year replay, governance, and API data flows.

---

## Data Flow & Governance Pipeline

```mermaid
flowchart LR
    S1["1. Raw Forecast GRIB2 (.grib2 + .idx)"] --> V1["SHA-256 Manifest Audit & Single-Cycle/Member Guards"]
    S2["2. Raw IMD NetCDF (indYYYY_rfp25.nc, -999.0 Mask)"] --> V1

    V1 -->|"eccodes Direct Read"| D1["De-Accumulate 3h/6h Overlapping Steps + Clamp [-0.15, 0) mm"]
    V1 -->|"netCDF4 Read"| D2["Extract 4,964 Mainland Indian Cells (0.25 deg Lattice)"]

    D1 --> T1["Check 03:00-03:00 UTC Causality (Reject Lead 0, Leads 10-16, Non-00Z)"]
    T1 --> S3["Flip N->S & Slice Lat [206..334] Lon [266..400] (0.00000000 deg Offset)"]
    D2 --> S3

    S3 -->|"Phase 0 Prototype: matched_cases.csv (59,568 rows)"| DQ["DQ Telemetry & Exclusion Audit (matched_samples_dq_summary.json + excluded_cases.csv)"]
    S3 -->|"Phase 3 Planned Store (AUD-012): Partitioned Parquet/Zarr"| STORE["Governance-Locked Offline Replay Store (Gitignored per C5)"]

    STORE -->|"Forecast Features (t <= t0)"| FEAT["Causal Predictor Pipeline"]
    STORE -->|"Verification Obs (Offline Only)"| TGT["Bust Labeler Y using Frozen C4 tau"]

    FEAT --> SPLIT["Chronological Split (>= 9-Day Purge Gap)"]
    TGT --> SPLIT

    SPLIT --> CAL["Model Training + Out-of-Sample Calibrator + OOD Detector (Phase 3 Planned)"]
    CAL --> ART["Signed Artifact Bundle -> Runtime Replay Scorer"]

    ART --> API["Safe Redacted JSON API Response: TRUST / CAUTION / ABSTAIN (Zero Raw IMD Exposure)"]
```

---

## Provenance & Security Checkpoints

| Checkpoint | Enforced Control |
|---|---|
| **Ingress Manifest** | SHA-256, ETag, byte-length check ([access_manifest.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/access_manifest.json) pattern) |
| **Quantization Audit** | Logs separate India-valid (`9,561` clamps, min `-0.09 mm`) vs global clamp telemetry; halts below `-0.15 mm` |
| **VCS / Redistribution Lock (`C5`)** | Raw & derived cell-level IMD datasets remain under gitignored paths (`data/raw/`, `data/interim/`, `data/processed/`) |
| **Runtime Egress (`Phase 1 + Future Phase 3`)** | Secret redaction ([redaction.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/utils/redaction.py)), traceback suppression ([exceptions.py](file:///D:/Jalpaiguri%20Hackathon/backend/app/core/exceptions.py)), correlation tracing (`X-Correlation-ID`) |
