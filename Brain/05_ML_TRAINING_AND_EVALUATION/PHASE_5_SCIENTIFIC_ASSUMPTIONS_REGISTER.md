# CASTGUARD — Phase 5 Scientific Assumptions Register

**Date:** `2026-12-03`

| ID | Scope | Scientific Assumption / Non-Negotiable Constraint | Verification |
|---|---|---|---|
| `P5-SA-01` | Chronological Split (`5.1`) | No approved fixed year cutoffs exist in `2000–2019`; Phase 5 defines chronological ratios as **`PROPOSED`** (`60%/20%/20%` by sorted event groups) separated by strict `purge_gap_days >= 9` days (`C2` Lead 1–9 bound) and grouped strictly by `(issue_date_utc)` / `event_group_id` so correlated grid cells never cross splits | `backend/model_training/splitting.py` |
| `P5-SA-02` | Training-Only Fitting (`5.2–5.4`) | Imputation/scaling statistics (median imputer + standardizer for spread-only baseline, LightGBM tree splits, class weights) fit **strictly on train split only** (`0` val/test access) | Part 1 & Part 2 unit tests |
| `P5-SA-03` | Validation-Only Calibration (`5.6`, `5.8`) | Platt/Isotonic calibrators fit strictly on **disjoint validation predictions**, never test labels; insufficient validation sample or single-class folds fail closed (`CalibrationUnavailableError`) | `calibration.py` tests |
| `P5-SA-04` | Identical Test Population (`5.5`) | Historical Baseline, Spread-Only Baseline, and LightGBM must evaluate on the **exact identical ordered `(event_id, cell_index)` test IDs** (`TEST_POPULATION_MISMATCH` if altered) | `comparison.py` tests |
| `P5-SA-05` | Prevalence & Undefined Metric Honesty (`5.7`) | Zero-positive test sets render Precision / F1 / PR-AUC as **`None` (undefined)** rather than `0.0`; PR-AUC is always reported alongside `positive_prevalence` | `metrics.py` tests |
| `P5-SA-06` | `P(BUST)` Safety Semantics | `P(BUST)` quantifies precipitation error threshold exceedance ONLY (`!= P(FLOOD)`); LightGBM is never assumed superior to simpler baselines | `Brain/00_MASTER_INDEX/backend_brain.md` |
