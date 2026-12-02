# CASTGUARD Phase 6 — Test Report

**Command:** `.venv\Scripts\python.exe -m pytest backend/tests/runtime backend/tests/phase3/test_runtime_scoring_api.py -v`  
**Phase 6 Runtime + API Subset Result:** `24 passed, 1 warning in 3.67s` (`21` new Phase 6 tests + `3` existing Phase 3 API tests)

| Test Suite | Subphases | Passed | Key Scenarios Verified |
| :--- | :--- | :--- | :--- |
| [`test_input_quality.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_input_quality.py) | `6.1` | `4/4` | Valid input, missing/null, NaN/Inf/negative, wrong units, bad/naive timestamps, window mismatch, future leakage, dup/missing/unexpected members, incomplete features |
| [`test_scope_validator.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_scope_validator.py) | `6.2` | `2/2` | Supported baseline, unsupported basin/cell/mask/product/version/var/lead/grid/ensemble/temporal coverage |
| [`test_compatibility.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_compatibility.py) | `6.3` | `3/3` | Compatible synthetic bundle, synthetic-in-prod rejection, missing/corrupt SHA-256 rejection, schema/target/calibrator/QC-leak mismatches |
| [`test_prediction.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_prediction.py) | `6.4` | `2/2` | Verified Phase 5 LightGBM + calibrator transform, model/calibrator exceptions, non-finite & `[0, 1]` out-of-range failures |
| [`test_threshold_policy.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_threshold_policy.py) | `6.5` | `2/2` | Default PROPOSED policy C4 block, missing policy, test-set tuning rejection, version mismatch, SHA-256 tamper detection |
| [`test_decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_decision_engine.py) | `6.6–6.8` | `2/2` | Exact `"No elevated bust signal"`, CAUTION threshold/wording, mandatory fail-closed ABSTAIN `p_bust=None` |
| [`test_reason_codes.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_reason_codes.py) | `6.9` | `1/1` | Registry coverage, severity/descriptions, duplicate code/stable_id rejection |
| [`test_evidence.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_evidence.py) | `6.10` | `2/2` | Provenance-backed categories, fact/model separation, missing evidence rejection |
| [`test_response_invariants.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_response_invariants.py) | `6.11` | `1/1` | All 10 boundary invariant acceptance & rejection assertions |
| [`test_runtime_integration.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_runtime_integration.py) | `6.12` | `2/2` | End-to-end production fail-closed ABSTAIN, synthetic TRUST/CAUTION flows, FastAPI endpoint & exception interception |
