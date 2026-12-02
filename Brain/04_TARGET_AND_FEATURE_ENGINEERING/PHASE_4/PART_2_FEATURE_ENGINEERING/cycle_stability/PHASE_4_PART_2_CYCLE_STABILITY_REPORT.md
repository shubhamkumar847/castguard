# CASTGUARD — Phase 4.12 Cycle Stability Report

**Subphase:** `4.12` — Forecast Cycle Stability | **Status:** **`IMPLEMENTED_WITH_LIMITATIONS` (Schema, Causal Gate & Unavailable State Ready; Historical `2000–2019` Prior Cycles Not Locally Downloaded)**  
**Module:** [cycle_stability.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/cycle_stability.py)

---

## 1. Strict Causality & Missing Cycle Behavior

- Evaluates `cycle_diff_mean_mm = F_current_mean - F_prior_mean` and `cycle_abs_change_mean_mm = |F_current_mean - F_prior_mean|` ONLY when a prior cycle is provided with explicit **`prior_cycle_init_utc < t0`**, explicit **`prior_cycle_available_utc <= t0`**, exact window alignment (`prior_valid_window == current_valid_window`), and valid `5` approved `C1` members.
- Never infers historical availability from nominal init time alone (`CYCLE_CAUSALITY_VIOLATION` if `prior_cycle_available_utc is None`), and NEVER replaces missing cycle history with `0.0` (`cycle_comparison_available=False`, deltas `None`).
