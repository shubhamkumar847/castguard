# CASTGUARD — Phase 4.11 Lead-Time Features Report

**Subphase:** `4.11` — Forecast Lead-Time Features | **Status:** **`DONE` (Enforces Approved `C2 = Option A` Scope)**  
**Module:** [lead_time.py](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/lead_time.py)

---

## 1. Lead-Time Features & Validation

- Encodes identical train/inference representations:
  - `lead_day` (`int`, `day`): strict integer in `1..9` (`APPROVED_C2_LEAD_DAYS`).
  - `lead_window_end_hour` (`int`, `hour`): exact `24 * lead_day + 3` (`27..219 h`) matching `expected_03utc_window` from `00 UTC`.
- Rejects Lead `<= 0` (non-causal overlap), Lead `>= 10` (`OUT_OF_SCOPE_HORIZON`), and non-`00Z` cycles cleanly via `validate_lead_day` and `expected_03utc_window`.
