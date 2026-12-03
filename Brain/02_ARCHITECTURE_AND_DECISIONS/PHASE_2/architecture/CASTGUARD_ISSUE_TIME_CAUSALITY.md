# CASTGUARD — Issue-Time Causality (`t0`) Contract Diagram

**Date:** `2026-12-02`  
**Invariant Law:** At forecast issue time $t_0$, **zero verification observations `O(D)` ending at or after `t0` and zero future NWP/climatic statistics** may enter inference features or OOD/calibration scaling.

---

## Temporal Causality & Verification Separation (`00 UTC` Cycle Example)

```mermaid
sequenceDiagram
    participant HIST as "Strictly Past Inputs (t <= t0 - 21h)"
    participant FCST as "Forecast Issue Cycle t0 (Day D 00:00 UTC)"
    participant INFER as "Plane B Inference Boundary (TRUST / CAUTION / ABSTAIN)"
    participant OBS_D as "IMD Day D Observation (Ends D 03:00 UTC = t0 + 3h)"
    participant TGT as "Offline Verification & Target Joiner (Plane A Only)"

    Note over HIST,FCST: "CAUSAL PERMITTED WINDOW (t_avail <= t0)"
    HIST->>INFER: "Permitted: Prior Forecast Cycle (D-1 00Z) & Static Terrain/Priors"
    FCST->>INFER: "Permitted: GEFSv12 Members c00, p01..p04 apcp_sfc & Synoptic Predictors at t0"
    INFER-->>INFER: "Run Structural/Causal Gate -> OOD Gate -> Calibrated P(BUST) Decision"

    Note over OBS_D,TGT: "FUTURE WINDOW RELATIVE TO t0 (t > t0) — STRICTLY FORBIDDEN AT INFERENCE"
    OBS_D--xINFER: "BLOCKED! IMD Day D ends +3h AFTER t0 (03:00 UTC > 00:00 UTC)"
    TGT--xINFER: "BLOCKED! Verification O(D+k) & Bust Label Y never enter Inference Boundary"

    FCST->>TGT: "Lead Days 1..9 Windows: [D 03Z .. D+9 03Z] (003-219h)"
    OBS_D->>TGT: "Lead 0 [-21h, +3h] REJECTED (NON_CAUSAL_PRE_ISSUE_WINDOW)"
    TGT-->>TGT: "Post-Event Offline Evaluation Only (t > valid_window_end_utc): Brier, ECE, PR-AUC"
```

---

## Chronological Evaluation Split Diagram (Zero Leakage)

```mermaid
flowchart LR
    T1["Training Window (e.g., 2000-2013 Monsoons)"] --> G1["Purge Gap >= 9 Days"]
    G1 --> T2["Out-of-Sample Calibration & Validation Window (e.g., 2014-2016)"]
    T2 --> G2["Purge Gap >= 9 Days"]
    G2 --> T3["Locked Held-Out Test Window (e.g., 2017-2019 / C1 Scope)"]
```

- **Key Guarantee:** Scalers, climatological references, isotonic/Platt calibrators, and OOD thresholds are fitted strictly on earlier windows (`T1`, `T2`) and never observe future test error residuals (`T3`).
- **Sample Correlation Ban:** Spatial grid cells (`4,964` per event) and consecutive forecast leads (`L1..L9`) sharing calendar dates are **never split randomly across folds** (`AUD-009`).
