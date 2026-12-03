# CASTGUARD — Subphase 3.7 Report: BUST Target, Labels & Label Engineering

**Subphase ID:** `3.7`  
**Honest Completion Status:** **`IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (for Production Labels Pending `C4`)**  
**Why Not Marked `DONE`:** **`C4` (`OPEN`)** — Project Owner has not approved BUST target formulation (`T1`/`T2`/`T3`) or numeric $\tau$. Engineering does **NOT** invent $\tau$ or generate production labels without Owner authorization.

---

## 1. Implemented Functionality

- **Module:** [labeling.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/labeling.py) (`BustLabelEngine`, `LabelingApprovalContract`, `LabelPairInput`, `RestrictedLabelRecord`, `ExcludedLabelRecord`, `LabelQualityReport`, `LabelEngineResult`, `assert_features_free_of_label_leakage`)
- **Preserved Guard:** `compute_bust_labels_guarded` in [causality.py](file:///D:/Jalpaiguri%20Hackathon/backend/pipelines/causality.py)
- **Target Formulations Supported (Post-C4):**
  - `T1`: $|F - O| > \tau$
  - `T2`: $(O - F) > \tau$ (optional $O \ge R_{\min}$ floor)
  - `T3b`: Dual-head `(T1, T2)` emitting separate `y_bust` and `y_bust_under`
- **Controls & Governance:**
  - Enforces `LabelingApprovalContract.assert_permitted()` -> raises `BlockedDecisionError("C4_OPEN")` unless `c4_approved_by_owner=True` or caller explicitly passes `is_synthetic_non_production=True`.
  - Validates exact `C1` product/members, `C2` Lead 1–9 & `03:00–03:00 UTC` matching, duplicate `(event_id, cell_index)` rejection, missing/NaN/negative observations, and incomplete event exclusion (`ExcludedLabelRecord`).
  - Separates `RestrictedLabelRecord` completely from inference features (`assert_features_free_of_label_leakage`) and computes deterministic `labels_sha256` & `config_digest` reproducibility manifests.

---

## 2. Verification Evidence

- **Test Suite:** [test_labeling_engine.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_labeling_engine.py) (`test_c4_gate_blocks_production_labeling_by_default`, `test_t1_t2_t3b_positive_negative_and_exact_boundary_behavior`, `test_missing_invalid_incomplete_exclusion_and_determinism`, `test_duplicate_event_temporal_mismatch_and_leakage_rejection`) + [test_end_to_end_pipeline.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase3/test_end_to_end_pipeline.py).

---

## 3. Remaining Gate

- Production execution remains **strictly `BLOCKED`** until Project Owner approves **`C4`** (`T1`/`T2`/`T3` and domain policy for $\tau$).
