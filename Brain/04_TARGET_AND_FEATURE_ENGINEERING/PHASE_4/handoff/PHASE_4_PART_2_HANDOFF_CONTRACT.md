# CASTGUARD — Phase 4 Part 2 Handoff Contract (`4.7`–`4.15`)

**Date:** `2026-12-03` | **Schema Version:** `4.7_feature_schema_v1` | **Handoff Status:** `IMPLEMENTED_WITH_LIMITATIONS_READY_FOR_OWNER_REVIEW`

- **Machine-Readable Manifest:** [PHASE_4_PART_2_HANDOFF_MANIFEST.json](file:///D:/Jalpaiguri%20Hackathon/PHASE_4_PART_2_HANDOFF_MANIFEST.json)
- **Downstream Join Keys Preserved:** `["event_id", "cell_index", "issue_time_utc", "lead_day"]`
- **Model Inputs (`18` predictors) vs Operational Quality Flags (`10` fields):** Explicitly declared in [feature_schema.json](file:///D:/Jalpaiguri%20Hackathon/backend/phase4_features/feature_schema.json); Phase 3 `causal_v1` (`7` predictors) maps losslessly via `Part2FeatureOutput.to_phase3_causal_v1()`.
- **Hold / Freeze Notice:** Phase 4 is **NOT frozen** and Phase 5 is **NOT started** pending Project Owner review and `C4`/`C5` decisions.
