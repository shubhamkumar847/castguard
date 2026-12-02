# CASTGUARD — Phase 4.5 Independent Label Validation Report

**Subphase:** `4.5` — Label Validation  
**Status:** **`IMPLEMENTED_WITH_LIMITATIONS` / `BLOCKED` (Verified on Synthetic & Boundary Scenarios; Production Labels Await `C4`)**  
**Test Suite:** [test_part1_target_and_labels.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase4/test_part1_target_and_labels.py)

---

## 1. Executed Independent Validation Checks

1. **Boundary Strictness (`< tau`, `== tau`, `> tau`):** Verified `10.0 vs 34.9` (`0`), `10.0 vs 35.0` (`0`, strict `>` rule), and `10.0 vs 35.1` (`1`) at `tau_mm=25.0`.
2. **Step-by-Step Cross-Check:** `execute_part1_pipeline` independently recomputes every label via `ForecastErrorEngine` (`4.2`) + `ThresholdApplicationEngine` (`4.3`) and asserts `mismatches_detected == 0` against `BustLabelEngine` (`4.4`).
3. **Missingness & Incomplete Event Audits:** Missing `None`, `NaN`, and `event_complete=False` records excluded cleanly with explicit reason codes (`MISSING_OBSERVATION`, `INVALID_OBSERVATION_VALUE`, `INCOMPLETE_EVENT`).
4. **Duplicate & Mismatch Rejection:** Duplicate `(event_id, cell_index)` raises `DUPLICATE_EVENT_CELL`; `-3h` temporal shift raises `Temporal mismatch`; off-grid coordinates (`20.13°`) raise `ContractValidationError`.
5. **Determinism & Anti-Leakage:** Reversed input order yields bit-identical `labels_sha256`; `assert_features_free_of_label_leakage(["fcst_ens_mean_mm", "y_bust"])` raises `LABEL_TO_FEATURE_LEAKAGE`.
