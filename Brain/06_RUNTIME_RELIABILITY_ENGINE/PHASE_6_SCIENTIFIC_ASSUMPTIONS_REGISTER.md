# CASTGUARD Phase 6 — Scientific Assumptions Register

| ID | Assumption / Boundary | Status | Impact If Violated |
| :--- | :--- | :--- | :--- |
| `P6-ASM-01` | `P(BUST)` strictly measures calibrated probability of exceeding an approved forecast-error threshold, NEVER flood risk or rainfall occurrence | `APPROVED_CONTRACT` | Safety misrepresentation (mitigated by mandatory response wording & disallowed claim checks) |
| `P6-ASM-02` | All inference inputs satisfy `t_avail <= t0` (`issue_time_utc`); future verification fields are invalid at inference time | `APPROVED_CONTRACT` (`2.3`) | Target/future leakage (`ISSUE_TIME_CAUSALITY_*` abort to `ABSTAIN`) |
| `P6-ASM-03` | Approved scope is `GEFSv12_reforecast` (2000–2019, 00Z, 5 members `c00, p01..p04`), Days 1–9 (`03Z–03Z` lossless), `0.25°` Indian mainland (`4,964` valid cells inside `129×135`) | `APPROVED_CONTRACT` (`C1–C3`) | Silent domain/product shift (`SCOPE_*` abort to `ABSTAIN`) |
| `P6-ASM-04` | While `C4=OPEN`, no scientifically approved decision threshold exists; runtime policy MUST default to `PROPOSED` / unapproved (`POLICY_NOT_APPROVED`) forcing `ABSTAIN` | `ACTIVE_GATE` (`C4=OPEN`) | Fabricated operational `TRUST`/`CAUTION` without owner sign-off |
| `P6-ASM-05` | Phase 5 bundle `v0.1.0-synth` is purely synthetic software fixture evidence; runtime compatibility MUST reject synthetic artifacts in production mode | `ACTIVE_SAFEGUARD` | False deployment of synthetic test artifact as operational model |
| `P6-ASM-06` | Basic finite/range/missingness/schema checks do NOT constitute complete meteorological regime OOD protection; advanced OOD detector is `DEFERRED` pending `C4`/`C5` data | `DEFERRED_STRETCH` | Overclaiming OOD safety coverage |
