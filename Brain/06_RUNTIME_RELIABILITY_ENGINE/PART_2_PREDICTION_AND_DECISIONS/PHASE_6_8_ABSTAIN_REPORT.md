# CASTGUARD Phase 6.8 — Mandatory Fail-Closed ABSTAIN State Report

- **Objective:** Guarantee deterministic fail-closed `ABSTAIN` (`state="ABSTAIN"`, `abstained=True`, `p_bust=None`) whenever validation, scope, compatibility, calibration, finite bounds, policy approval, or internal execution fails.
- **Files Created:** [`decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/decision_engine.py), [`test_decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_decision_engine.py).
- **Safety Guarantees:** Never fabricates `0.0` or residual raw probabilities on abstention; active by default while `C4=OPEN` and `C5=OPEN`.
- **Final Status:** Implementation: `COMPLETE` | Testing: `PASSED` | Scientific Approval: `APPROVED_DEFAULT_SAFEGUARD` | Production Readiness: `ACTIVE_FAIL_CLOSED`.
