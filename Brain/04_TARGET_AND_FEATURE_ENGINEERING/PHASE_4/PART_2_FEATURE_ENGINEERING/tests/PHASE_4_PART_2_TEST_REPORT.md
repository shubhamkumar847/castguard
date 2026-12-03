# CASTGUARD — Phase 4 Part 2 Test Report (`4.7`–`4.15`)

**Date:** `2026-12-03`  
**Test Files:**
- [test_feature_schema.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase4/test_feature_schema.py) (`2` cases: valid 28-field schema, duplicate ban, invalid type/unit/order/extra/missing/null bans)
- [test_ensemble_centre_spread_agreement.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase4/test_ensemble_centre_spread_agreement.py) (`2` cases: hand-calculated `[2,4,6,8,10]`, constant/zero/partial/1-member/0-member, undefined reference error, NaN/negative rejection)
- [test_lead_time_cycle_quality_leakage.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase4/test_lead_time_cycle_quality_leakage.py) (`4` cases: Leads `1–9` & `0`/`-1`/`10` rejections, cycle availability `<= t0` vs `> t0` vs missing timestamp vs misaligned window, distinct zero/missing/invalid quality, deep nested & timestamp leakage)
- [test_part2_integration.py](file:///D:/Jalpaiguri%20Hackathon/backend/tests/phase4/test_part2_integration.py) (`2` cases: determinism SHA-256, Part 1 handoff compatibility, exact Phase 3 `causal_v1` projection equality, `PARTIAL` projection block & nested metadata leak rejection)

*Full project regression test counts (`Phase 0 + 1 + 3 + 4 Part 1 + 4 Part 2`) verified in post-edit Section 10 audit.*
