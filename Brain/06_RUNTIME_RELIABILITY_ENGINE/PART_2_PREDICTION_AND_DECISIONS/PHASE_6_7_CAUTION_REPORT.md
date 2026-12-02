# CASTGUARD Phase 6.7 — CAUTION State Report

- **Objective:** Emit `CAUTION` (`label = "Elevated bust signal"`, `reason_codes = ["DECISION_ELEVATED_BUST_SIGNAL"]`) when calibrated `p_bust >= policy.theta_caution` under full validation, compatibility, and approved policy gates.
- **Files Created:** [`decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/decision_engine.py), [`test_decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_decision_engine.py).
- **Safety Guarantees:** Bound exclusively to calibrated probability + approved threshold policy; explicitly clarifies forecast error risk status rather than official weather or flood warnings.
- **Final Status:** Implementation: `COMPLETE` *(Framework)* | Testing: `PASSED` (covered in `test_decision_engine.py`) | Scientific Approval: `BLOCKED` (`C4=OPEN`) | Production Readiness: `BLOCKED`.
