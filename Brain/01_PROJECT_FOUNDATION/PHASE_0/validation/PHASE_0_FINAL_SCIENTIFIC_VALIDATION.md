# CASTGUARD — Phase 0 Final Scientific Validation

**Validation Date:** `2026-12-02`  
**Scientific Guardrails Preserved:** `P(BUST)` = forecast error exceedance probability (NOT flood probability); no weather forecast generation; no evacuation/safety claims; approved `TRUST` wording `"NO ELEVATED BUST SIGNAL"`; strict issue-time causality (`t0`).

---

## 1. Verified Scientific Foundation (Post-Remediation)

1. **Archive & Member Scope (`C1` Context):**
   - Verified directly against NOAA specification & `23` local GRIB2 files + `21` `Days_1-10` `.idx` sidecars: `2000–2019` GEFSv12 Reforecast runs once daily at `00 UTC` with `5` daily members (`c00`, `p01..p04`) and `11` on Wednesdays (`p05..p10`), contrasting with the pitch deck's `31`-member operational GEFSv12 (`noaa-gefs-pds`, Sep 2020+).
2. **Causal `03:00–03:00 UTC` Temporal Physics (`C2` Context):**
   - Exact `03:00–03:00 UTC` (`08:30–08:30 IST`) pairing verified mathematically and programmatically for **`00 UTC` Lead Days `1–9` (`003–219 h`)**.
   - Lead `0` (`[-21, +3]h`) rejected as non-causal (`NON_CAUSAL_PRE_ISSUE_WINDOW`); Leads `10–16` rejected due to missing `03 UTC` boundaries (`MISSING_03UTC_BOUNDARY_IN_6HOURLY_RANGE`, `0.50°` grid).
   - Non-`00 UTC` issuance explicitly guarded (`UNSUPPORTED_NON_00UTC_ISSUE_CYCLE`); missing verification dates across Dec&rarr;Jan boundaries explicitly guarded (`MISSING_IMD_VERIFICATION_DATE`).
3. **Quantization De-Accumulation (`AUD-006` Solved):**
   - Verified across all `23` GRIB2 files globally (worst `-0.100000 mm`) and now reported separately in [matched_samples_dq_summary.json](file:///D:/Jalpaiguri%20Hackathon/data/reports/phase0/matched_samples_dq_summary.json):
     - **Indian mainland valid cells (`4,964 × 60` evaluations):** **`9,561` negative clamps (`3.21%`)**, worst pre-clamp difference **`-0.090000 mm`**.
     - **Global grid (`721 × 1440 × 60` evaluations):** `3,210,427` negative clamps, worst pre-clamp difference `-0.100000 mm`.
4. **Spatial Lattice Alignment & Transboundary Domain Gap (`C3` Context):**
   - Exact `0.00000000°` lattice registration (`129 × 135`) across `4,964` constant mainland Indian cells (`12,451` masked `-999.0` cells).
   - No basin polygon exists locally; IMD masks `32.1%` (`26–28°N, 88–90°E`) to `49.9%` (`24–30°N, 88–97°E`) of northern/NE transboundary catchments.
5. **100% Member-Cell Traceability:**
   - All `297,840` member-cell values (`59,568` rows × `5` core members `c00..p04`) verified directly against raw GRIB2 with `0.000000 mm` max diff; `obs_imd_mm` matches `ind2019_rfp25.nc` within `0.000050 mm`.

---

## 2. Scientific Limitations & Pending Human Policies

- **Effective Sample Size (`AUD-009`):** `59,568` rows equal **`12` correlated forecast events (`3` consecutive days × `4` leads) spanning `6` overlapping IMD calendar dates (`2019-07-09..14`) and `1` July 2019 monsoon spell** over IDW-smoothed grids. Must never be split randomly or treated as ML training sufficiency.
- **Binary Leads `5–9` Multi-Member Scope:** Verified time-valid (`003–219h`) across all `21/21` local `Days_1-10` `.idx` sidecars and `2019070900 c00` full binary GRIB2; perturbed binary GRIB2s `p01..p04` stop at `102h` (`Leads 1–4`) due to `0.2` subsetting (`EXCLUDED_SINGLE_MEMBER_OUTSIDE_CORE_5MEMBER_SCOPE` in `excluded_cases.csv`).
- **Pending Project Owner Decisions (`C1–C5`):** Archive/member policy, Lead `1–9` cap, domain/basin/IMERG policy, approved bust error threshold $\tau$, and IMD derived-summary clearance remain **pending Project Owner decision**.
