# CASTGUARD — Phase 4 Part 1 Test Report (`4.1`–`4.6`)

**Date:** `2026-12-03`  
**Test Suite:** [test_part1_target_and_labels.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase4/test_part1_target_and_labels.py)

---

## 1. Test Cases & Verification Scope

| Test Function | Subphases Covered | Verified Invariants |
|---|---|---|
| `test_c4_gate_blocks_production_target_and_threshold` | `4.1`, `4.3` | `BlockedDecisionError("C4_OPEN")` on unapproved targets/null thresholds & frozen `ValidationError` immutability |
| `test_hand_calculated_forecast_errors_and_invalid_spatial_rejection` | `4.1`, `4.2` | `4/4` hand-calculated cases within `1e-9 mm`; off-grid lat, `None` obs, negative obs rejected |
| `test_threshold_boundary_below_equal_above_and_mismatches` | `4.3` | Below (`0`), exact equality (`0`), above (`1`), formula mismatch rejected |
| `test_part1_pipeline_validation_exclusions_duplicates_temporal_and_versioning` | `4.4`, `4.5`, `4.6` | Exclusion counts, `0` cross-check mismatches, deterministic SHA-256, leakage rejection, duplicate/temporal mismatch rejection, `INCOMPATIBLE_PART1_VERSIONS`, handoff flags (`part2_authorized_to_start=False`) |

*Combined Phase 0 + Phase 1 + Phase 3 + Phase 4 pytest result recorded after final documentation edits.*
