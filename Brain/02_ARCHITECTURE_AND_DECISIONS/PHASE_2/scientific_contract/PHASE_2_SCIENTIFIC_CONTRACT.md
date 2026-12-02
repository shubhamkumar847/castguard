# CASTGUARD — Consolidated MVP Scientific Contract

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Date:** `2026-12-02`  
**Contract Status:** **`PROVISIONAL — C1, C2 & C3 APPROVED (OPTION A EACH); C4–C5 REMAIN OPEN`**

---

## 1. Non-Negotiable Scientific Principles

1. **Purpose:** Evaluates the reliability of a **defined existing precipitation forecast**; does **NOT** generate forecasts, predict flood probability, issue flood warnings, recommend evacuation, or declare any location safe.
2. **Definition of `P(BUST)`:** Calibrated conditional probability that a defined existing precipitation forecast exceeds an approved forecast-error threshold (`C4`), conditioned strictly on information available at forecast issue time `t0`. **`P(BUST)` is NOT flood probability.**
3. **Reliability States:**
   - `TRUST` — fixed user-facing banner: **`"NO ELEVATED BUST SIGNAL"`** (never equates to guaranteed accuracy or flood safety).
   - `CAUTION` — elevated forecast bust risk signal requiring cross-check against independent guidance.
   - `ABSTAIN` — fail-closed refusal whenever inputs violate causality, scope (`C1–C3`), quality (`-0.15 mm` clamp guard / missing members), calibration availability, or out-of-distribution bounds.
4. **Issue-Time Causality (`t0`):** For cycle `t0 = Day D 00:00 UTC`, every inference feature satisfies $t_{\text{avail}}(x) \le t_0$. IMD Day-$D$ accumulation ends at `Day D 03:00 UTC` (`+3h` after `t0`) and is strictly forbidden as an inference feature; Lead `0` (`[-21h, +3h]`) is strictly non-causal (`NON_CAUSAL_PRE_ISSUE_WINDOW`).

---

## 2. Empirical Baseline Anchors (Verified in Phase 0)

- **Approved Temporal & Lead Horizon Contract (`C2 = Option A`, `APPROVED_BY_PROJECT_OWNER`; `0.4`):** **Lead Days `1–9` (`003–219 h`)** verified via **exact `03:00–03:00 UTC` lossless matching** (`eccodes` step de-accumulation with `[-0.15, 0) mm` quantization tolerance; `9,561` Indian valid clamps, worst `-0.0900 mm`). Forecasts beyond Day `9` (`Leads 10–16`, `0.50°` 6-hourly hybrid) are **OUT OF SCOPE** for initial MVP. Approval of `C2` does not establish model skill, calibration quality, or forecast reliability.
- **Approved Spatial Domain & Lattice Contract (`C3 = Option A`, `APPROVED_BY_PROJECT_OWNER`; `0.5`):** **Indian mainland `0.25°` grid-cell evaluation (`4,964` valid cells in `2019` `ind2019_rfp25.nc`, `0.00000000°` offset over `129 × 135`)**. No river basin polygon is required; transboundary basin expansion and `GPM IMERG` + Earthdata Login are **NOT selected** for initial MVP. Known limitations remain binding: IMD masks **`32.1%–49.9%`** of northern/NE catchment boxes, Indian mainland grid cells do not constitute full river-basin or transboundary headwater coverage (`basin_boundary_file_present = false`), `4,964` cells on `2019` do not guarantee valid observations everywhere across `2000–2019`, and `C3` approval implies zero model skill or calibration quality.
- **Approved Forecast Archive (`C1 = Option A`, `APPROVED_BY_PROJECT_OWNER`):** **GEFSv12 Reforecast (`2000–2019`), `00 UTC` daily initialization, uniform `5`-member core (`c00`, `p01..p04`)**. Operational `noaa-gefs-pds` (`2020+`, `31` members) is **NOT** part of the MVP baseline, must never be silently mixed with the `5`-member archive, and any future integration must carry separate metadata tagging, stratification, and independent calibration. Local `matched_cases.csv` (`59,568` rows) equals only **`12` correlated July 2019 events across `1` monsoon spell** — strictly unsuitable for ML training or skill estimation, and `C1` approval alone implies zero calibrated probability or ML skill.

---

## 3. Consolidated Sub-Phase Reference Index

- Scope & Requirements: [2.1_mvp_scope_and_requirements.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.1_mvp_scope_and_requirements.md)
- Forecast Product (**`C1` & `C2 = Option A` Approved**): [2.2_forecast_product_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.2_forecast_product_contract.md)
- Issue-Time Causality (`t0`): [2.3_issue_time_causality_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.3_issue_time_causality_contract.md)
- Bust Target (`C4`): [2.4_bust_target_definition.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.4_bust_target_definition.md)
- Error Threshold $\tau$ (`C4`): [2.5_error_threshold_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.5_error_threshold_contract.md)
- Probability Semantics (`P(BUST)`): [2.6_probability_semantics.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.6_probability_semantics.md)
- Reliability States (`TRUST`/`CAUTION`/`ABSTAIN`): [2.7_reliability_state_contract.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.7_reliability_state_contract.md)
- Spatial & Temporal Scope (**`C2` & `C3 = Option A` Approved**): [2.8_spatial_temporal_scope.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.8_spatial_temporal_scope.md)
- Data Governance (`C5`): [2.9_data_governance_and_provenance.md](file:///D:/Jalpaiguri%20Hackathon/Brain/02_ARCHITECTURE_AND_DECISIONS/PHASE_2/scientific_contract/2.9_data_governance_and_provenance.md)
