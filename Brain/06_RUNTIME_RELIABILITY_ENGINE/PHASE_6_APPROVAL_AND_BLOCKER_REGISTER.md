# CASTGUARD Phase 6 — Approval & Blocker Register

| Gate / Blocker ID | Status | Scope Affected | Required Owner Action |
| :--- | :--- | :--- | :--- |
| `C1` | `APPROVED_BY_PROJECT_OWNER` (`Option A`) | Forecast archive (`GEFSv12_reforecast`, 2000–2019, 00Z, 5 members) | Preserved unmodified |
| `C2` | `APPROVED_BY_PROJECT_OWNER` (`Option A`) | Lead Days `1–9`, lossless `03:00–03:00 UTC` | Preserved unmodified |
| `C3` | `APPROVED_BY_PROJECT_OWNER` (`Option A`) | `0.25°` Indian mainland `4,964` cells (`129×135`) | Preserved unmodified |
| `C4` | `OPEN` | Approved BUST target formulation and threshold $\tau$ | Formal target & $\tau$ selection |
| `C5` | `OPEN` | Multi-year IMD observation ingestion, storage & licensing | Formal IMD permission sign-off |
| `P5-SPLIT-POLICY` | `PROPOSED` | Phase 5 60/20/20 chronological + `>=9d` purge policy | Project Owner approval |
| `P5-LGBM-CFG` | `PROPOSED` | Phase 5 LightGBM hyperparameter & gate config | Project Owner approval |
| `P6-THRESHOLD-POLICY` | `PROPOSED` | Runtime `TRUST` / `CAUTION` probability threshold policy (`6.5`) | Validation-only threshold approval after `C4` |
| `AUD-013` | `UNRESOLVED` | Legacy master/roadmap source documents absent | Formal archival closure or reconciliation |
