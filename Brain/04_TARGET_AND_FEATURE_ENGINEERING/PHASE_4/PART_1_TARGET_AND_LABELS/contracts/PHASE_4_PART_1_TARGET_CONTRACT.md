# CASTGUARD — Phase 4.1 Target Contract

**Subphase:** `4.1` — Target Implementation  
**Version:** `4.1_target_spec_v1`  
**Status:** **`IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (for Production Execution Pending `C4`)**  
**Module:** [target_spec.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_target/target_spec.py)

---

## 1. Computational Target Formulations Supported

Let $F = \frac{1}{5}\sum_{m \in \{c00,p01..p04\}} F^{(m)}$ (`mm/day`) on GEFSv12 Reforecast (`00 UTC`, Lead Days `1–9`, `03:00–03:00 UTC` lossless matching) and $O$ (`mm/day`) denote the `0.25°` (`129 × 135`) IMD verification observation:

- **`T1`:** $Y_{T1} = \mathbb{I}(|F - O| > \tau)$
- **`T2`:** $Y_{T2} = \mathbb{I}((O - F) > \tau \land O \ge R_{\min})$
- **`T3b`:** Dual-head $(Y_{\text{abs}} = \mathbb{I}(|F - O| > \tau),\; Y_{\text{under}} = \mathbb{I}((O - F) > \tau_{\text{under}}))$

## 2. Aggregation Scope, Matching & Incomplete Obs Policy

- **Spatial Aggregation:** Cell-level `0.25°` Indian mainland grid (`(lat, lon)` lattice bounds `[6.5..38.5]` × `[66.5..100.0]`), validated via `validate_target_inputs()`.
- **Temporal Scope:** Exact `03:00–03:00 UTC` (`expected_03utc_window`).
- **Incomplete / Missing Policy:** Records flagged `event_complete=False` or with missing/NaN/negative `obs_imd_mm` are excluded and audited via reason codes (`MISSING_OBSERVATION`, `INVALID_OBSERVATION_VALUE`, `INCOMPLETE_EVENT`).
- **C4 Governance Lock:** `TargetDefinitionSpec.assert_permitted()` raises `BlockedDecisionError("C4_OPEN")` unless `c4_approved_by_owner=True` or caller explicitly passes `is_synthetic_non_production=True`.
