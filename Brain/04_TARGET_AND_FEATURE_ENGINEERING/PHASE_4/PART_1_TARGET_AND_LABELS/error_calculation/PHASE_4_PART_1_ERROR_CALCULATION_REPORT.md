# CASTGUARD — Phase 4.2 Forecast Error Calculation Report

**Subphase:** `4.2` — Error Calculation  
**Version:** `4.2_error_engine_v1`  
**Status:** **`WORKABLE_WITH_LIMITATIONS` (Calculation Engine & Hand-Check Verified; Production Multi-Year Verification `BLOCKED` on `C5`)**  
**Module:** [error_engine.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_target/error_engine.py)

---

## 1. Error Equations, Units & Sign Conventions

- **Units:** `mm/day` throughout.
- **Ensemble Mean:** $F_{\text{mean}} = \frac{1}{5}(F_{c00} + F_{p01} + F_{p02} + F_{p03} + F_{p04})$
- **Signed Error:** `signed_error_mm = F_mean - O` *(positive = forecast overprediction; negative = forecast underprediction)*
- **Absolute Error:** `abs_error_mm = |F_mean - O|`
- **Underprediction Excess:** `underprediction_excess_mm = O - F_mean` *(positive = observed rain exceeded forecast)*

## 2. Independent Hand-Calculated Verification (`tolerance_mm = 1e-9`)

| Case Name | `members_mm` Mean | `obs_mm` | Expected `signed_error_mm` | Expected `abs_error_mm` | Expected `underprediction_excess_mm` | Result |
|---|---|---|---|---|---|---|
| `exact_zero_dry` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `max_diff <= 1e-9` |
| `exact_agreement_wet` | `12.0` | `12.0` | `0.0` | `0.0` | `0.0` | `max_diff <= 1e-9` |
| `phase0_inspired_overprediction` | `240.0` | `90.0` | `+150.0` | `150.0` | `-150.0` | `max_diff <= 1e-9` |
| `extreme_underprediction` | `70.0` | `370.0` | `-300.0` | `300.0` | `+300.0` | `max_diff <= 1e-9` |

Spatial (`lat=20.13` off-lattice), missing (`None`), negative (`-0.5`), and temporal (`-3h`) mismatches raise `ContractValidationError` fail-closed.
