# CASTGUARD — Phase 4.10 Ensemble Agreement Report

**Subphase:** `4.10` — Ensemble Agreement & Disagreement | **Status:** **`IMPLEMENTED` (Verified on Hand Calculations; Zero Invented Rainfall Thresholds)**  
**Module:** [ensemble_agreement.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/ensemble_agreement.py)

---

## 1. Defensible Non-Arbitrary Agreement Metrics

1. **`fcst_pairwise_mad_mm` (`mm/day`):** Exact Gini mean absolute difference across all $k(k-1)$ ordered distinct member pairs ($k \ge 2$, else `None`): $\frac{1}{k(k-1)} \sum_{i \neq j} |x_i - x_j|$. Requires no arbitrary rainfall cutoff.
2. **`fcst_cv_dimensionless` (`dimensionless`):** $\text{std}(\text{ddof}=1) / \text{mean}$ when $k \ge 2$ and $\text{mean} > 0$, else `None` (safely avoids division by zero on dry ensembles).
3. **`fcst_dry_zero_agreement_frac` (`ratio`):** $\frac{\#\{x_i = 0.0\}}{k} \in [0, 1]$, physically well-defined zero-rain agreement.
4. **`fcst_ref_exceedance_frac` (`ratio`, Optional):** Computed ONLY when caller supplies a documented finite `reference_threshold_mm >= 0.0`; defaults to `None` and raises `UNDEFINED_REFERENCE_LEVEL` if required without a threshold. Agreement is NOT `P(BUST)`.
