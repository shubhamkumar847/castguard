# CASTGUARD — Phase 4.8 & 4.9 Ensemble Centre & Spread Statistics Report

**Subphases:** `4.8` Ensemble Centre & `4.9` Ensemble Spread | **Status:** **`IMPLEMENTED` (`WORKABLE` on Approved `C1` Members; Multi-Year Runs Await `C5`)**  
**Modules:** [ensemble_centre.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/ensemble_centre.py), [ensemble_spread.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/ensemble_spread.py)

---

## 1. Feature Definitions & Mathematical Conventions

All inputs restricted strictly to `APPROVED_C1_MEMBERS` (`c00`, `p01`, `p02`, `p03`, `p04`) in `mm/day`. Missing members are NEVER imputed as `0.0`:
- **`4.8` Centre:** `fcst_c00_mm` (`None` if missing), `fcst_ens_mean_mm`, `fcst_ens_median_mm`, `member_count=5`, `valid_member_count`, `valid_member_fraction`.
- **`4.9` Spread:**
  - `fcst_ens_std_mm`: Sample standard deviation with **`ddof=1`** when `valid_member_count >= 2` else `None`.
  - `fcst_ens_q25_mm`, `fcst_ens_q75_mm`, `fcst_ens_q90_mm`: Linear percentiles (`numpy.percentile(..., method="linear")`, `None` if `< 2`).
  - `fcst_ens_iqr_mm`: `q75 - q25`; `fcst_ens_min_mm`, `fcst_ens_max_mm`, `fcst_ens_range_mm = max - min` (`None` dispersion if `< 2`).

## 2. Scientific Notice

Ensemble spread measures member dispersion ONLY and is **NOT** a calibrated uncertainty or probability of a BUST (`P(BUST)`), nor does low spread guarantee forecast accuracy.
