# CASTGUARD Phase 7 — Approval & Blocker Register

| Gate / Blocker ID | Status | Impact on Phase 7 Serving | Required Action |
| :--- | :--- | :--- | :--- |
| `C1` | `APPROVED_BY_PROJECT_OWNER` (`Option A`) | Locked (`GEFSv12_reforecast`, 2000–2019, 00Z, 5 members) | Preserved unmodified |
| `C2` | `APPROVED_BY_PROJECT_OWNER` (`Option A`) | Locked (`Days 1–9`, `03Z–03Z` lossless) | Preserved unmodified |
| `C3` | `APPROVED_BY_PROJECT_OWNER` (`Option A`) | Locked (`0.25°` India `4,964` cells) | Preserved unmodified |
| `C4` | `OPEN` | Blocks operational `TRUST`/`CAUTION` scoring (`POLICY_NOT_APPROVED` -> `ABSTAIN`) | Owner decision on target & $\tau$ |
| `C5` | `OPEN` | Blocks operational multi-year replay catalog creation | Owner decision on IMD terms |
| `P5-SPLIT-POLICY` | `PROPOSED` | Blocks production artifact training | Owner approval |
| `P5-LGBM-CFG` | `PROPOSED` | Blocks production model training | Owner approval |
| `P6-THRESHOLD-POLICY` | `PROPOSED` | Blocks production `TRUST`/`CAUTION` activation | Validation-only approval post-`C4` |
| `AUD-013` | `UNRESOLVED` | Historical planning docs absent | Formal archival closure |
| `ADV-OOD` | `DEFERRED` | Full meteorological OOD deferred beyond basic checks | Future work post-`C4`/`C5` |
| `AUTH-CTRL` | `ABSENT_NOT_IMPLEMENTED` | API currently has no authentication/RBAC; deploy readiness blocked if serving non-public/restricted cases | Define access control before production exposure |
