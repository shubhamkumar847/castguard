# CASTGUARD Phase 5.1 — Chronological Split & Event-Grouping Safeguards Report

**Module:** [`splitting.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/splitting.py)  
**Test Suite:** [`test_splitting.py`](file:///D:/Jalpaiguri%20Hackathon/backend/model_training/tests/test_splitting.py)

## 1. Status Matrix

| Dimension | Status |
| :--- | :--- |
| Implementation | `COMPLETE` (`5.1_chronological_split_v1`) |
| Testing | `PASSED` (`4/4` tests in `test_splitting.py`, synthetic fixtures) |
| Scientific approval | `PROPOSED` (`P5-SPLIT-POLICY` pending Project Owner approval) |
| Data readiness | `BLOCKED` (`C4=OPEN`, `C5=OPEN`, only 3 init days in Phase 0 matched sample) |
| Production readiness | `BLOCKED` (fail-closed `BlockedDecisionError` unless synthetic mode) |

## 2. Safeguards Implemented

1. **Issue-Time Causality & Schema Check:** `Phase5SampleRecord` requires timezone-aware UTC `issue_time_utc`, exact `4.7_feature_schema_v1` ordered keys, and zero post-issue leakage via `assert_no_nested_leakage`.
2. **Event/Date Group Integrity:** Groups samples by `event_group_id` / UTC issue date so multi-cell/multi-lead forecast members issued on the same date cannot span multiple splits.
3. **Mandatory Purge Gap (`>= 9` days):** Enforces `purge_gap_days >= 9` across both `train -> val` and `val -> test` boundaries to eliminate overlapping GEFSv12 Days 1–9 valid-window leakage per C2.
4. **Fail-Closed Gates:** Rejects empty sets, duplicate `(event_id, cell_index)` pairs, group-date conflicts, purge-exhausted date spans, and unapproved production split calls.
5. **Deterministic Digests:** Produces sorted SHA-256 hashes per partition (`partition_sha256`), full input dataset (`dataset_sha256`), policy config (`config_digest`), and manifest (`manifest_sha256`).
