# CASTGUARD Phase 6.6 — TRUST State Report

- **Objective:** Emit `TRUST` (`label = "No elevated bust signal"`) strictly when input quality, C1–C3 scope, artifact compatibility, calibrated `p_bust` in `[0, 1]`, and an `APPROVED` threshold policy (`p_bust < theta_caution`) are all verified.
- **Files Created:** [`decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/runtime/decision/decision_engine.py), [`test_decision_engine.py`](file:///D:/Jalpaiguri%20Hackathon/backend/tests/runtime/test_decision_engine.py).
- **Safety Guarantees:** Exact wording `"No elevated bust signal"`, paired reason code `DECISION_NO_ELEVATED_BUST_SIGNAL`, explicit disclaimer that `TRUST` does NOT guarantee forecast accuracy or flood/disaster safety, and fail-closed `ABSTAIN` under unapproved policy.
- **Final Status:** Implementation: `COMPLETE` *(Framework)* | Testing: `PASSED` (covered in `test_decision_engine.py`) | Scientific Approval: `BLOCKED` (`C4=OPEN`) | Production Readiness: `BLOCKED`.
