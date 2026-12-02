# CASTGUARD — Revised Master Plan
## Evidence-Driven MVP, Technical Architecture Blueprint & Team Execution Plan

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Hackathon:** Paradigm Shift Hackathon 2026 · IEEE Student Branch, JGEC  
**Problem Statement:** Real-Time Multi-Source Flood Early Warning for River Basins  
**Problem Statement ID:** ZONE 011  
**Theme:** Disaster Management / AI  
**Category:** Software Development  
**Team:** HexArk  
**Institution:** MCKV Institute of Engineering  
**Document status:** Revised planning baseline — pending team approval  
**Version:** 2.0

> **Core message:** Know when the forecast cannot be trusted.

---

# 0. How to Use This Document

This document is the team's shared source of truth for project scope, MVP decisions, technical design, data requirements, member responsibilities, integration contracts, and execution checkpoints.

It is based on:
1. The team's six-slide CASTGUARD submission presentation.
2. Two independent reviews of the earlier master plan.
3. A focused verification of the most important public data-access claims.
4. Engineering recommendations explicitly labelled as proposals where the presentation or available evidence does not define a final choice.

**Decision labels used throughout:**
- **CONFIRMED BY PROJECT DECK** — explicitly stated in the submitted presentation.
- **VERIFIED EXTERNAL FACT** — supported by an external source listed in References.
- **PROPOSED DECISION** — recommended for the MVP; the team must approve it.
- **OPEN / GO-NO-GO** — must be tested before the team commits to implementation.
- **STRETCH GOAL** — not required for a successful first prototype.

Do not treat a proposed schema, endpoint, threshold, dataset pairing, or folder structure as already implemented.

---

# 1. Executive Summary

CASTGUARD is a **forecast-reliability intelligence layer** for river-basin flood early-warning workflows. It consumes selected outputs from existing Numerical Weather Prediction (NWP) systems and estimates whether a defined forecast is likely to exceed a pre-agreed, variable-specific error threshold.

CASTGUARD answers four questions:

1. **Where?** Which basin region or grid cell is being assessed?
2. **When?** Which forecast issue cycle, valid window, and lead time are being assessed?
3. **How likely is forecast failure?** What is the estimated probability that the defined forecast exceeds its error threshold (`P(BUST)`)?
4. **Why should the result be reviewed?** What evidence, data-quality flags, model version, and source provenance support the result?

The output is a reliability assessment:
- **TRUST / NO ELEVATED BUST SIGNAL** — no elevated bust signal detected within the model's validated scope. This is not a guarantee that the forecast is correct.
- **CAUTION** — elevated or conditional bust risk; additional review is recommended.
- **ABSTAIN** — no probability is issued because input quality, model scope, or available evidence is inadequate.

## 1.1 The essential boundary

`P(BUST)` is the probability that a **specified weather forecast** exceeds a defined error threshold when compared with an accepted verification source.

It is **not**:
- flood probability;
- a new rainfall forecast;
- a river-level or discharge forecast;
- an official flood warning;
- an evacuation instruction.

CASTGUARD does not replace NWP providers, hydrological models, river gauges, official agencies, forecasters, or emergency instructions.

## 1.2 How CASTGUARD supports the flood problem statement

The flood-use connection must be visible in the working demo:

1. A forecaster reviews rainfall guidance for a selected upper-basin region.
2. CASTGUARD assesses the reliability of the selected forecast source and lead time.
3. If the reliability assessment is `CAUTION`, the dashboard identifies the forecast that deserves additional scrutiny and shows the evidence.
4. The forecaster cross-checks other available rainfall guidance, upstream gauges, hydrological analysis, and official information before making any operational decision.

The reliability score is an input to human review. It is not a flood warning.

---

# 2. Review Findings and Decisions

Two independent reviews assessed the previous plan at 77/100 and 67/100. The exact scores are subjective and should not be treated as scientific measurements. The useful part is the overlap and the evidence behind the criticisms.

| Finding | Review agreement | Revised decision |
|---|---|---|
| `P(BUST)` is clearly distinguished from flood probability | Both reviews | Preserve this boundary in code, API, UI, PPT, and demo narration |
| Historical forecast and verification data are the largest feasibility risk | Both reviews | Make data access the first go/no-go checkpoint |
| The project needs a more visible connection to basin flood workflows | Both reviews | Demonstrate how a rainfall forecast reliability flag changes the next human review step |
| The first version is over-scoped | Both reviews | Reduce to one basin, one product, one variable, one replay pipeline, one endpoint, one dashboard view |
| Baseline comparison is missing | Both reviews | Add historical-rate and spread-only baselines |
| Bust definition is not sufficiently precise | Second review | Define the forecast quantity, verification source, time window, spatial support, metric, and threshold before model training |
| No explicit dates/checkpoints | Both reviews | Use relative checkpoints until the event deadline is confirmed; assign owners and go/no-go decisions |
| Backend owner has too many critical-path tasks | Second review | Delegate data, security, frontend contract, testing, and documentation work with explicit handoffs |
| `confidence: limited` is undefined | Second review | Remove free-text confidence until a measurable definition exists |
| `TRUST` may sound too strong | Both reviews | Prefer UI label `NO ELEVATED BUST SIGNAL`; keep internal enum if needed for compatibility |
| Real-time ingestion is not demonstrated | Second review | Define live ingestion as a stretch goal; MVP is reproducible historical replay |
| ECMWF historical data access is constrained | Second review | Do not make ECMWF/AIFS archive access a critical MVP dependency |

**Plan principle:** prove one narrow, reproducible workflow before expanding the number of sources, variables, regions, or features.

---

# 3. Problem Statement, Motivation and Differentiation

## 3.1 Official problem statement

**Real-Time Multi-Source Flood Early Warning for River Basins.**

River-basin early warning relies on meteorological forecast guidance, rainfall observations, river gauges, hydrological analysis, and official warnings. A decision-maker must understand not only what a forecast says, but also how much confidence to place in it for a particular location and lead time.

## 3.2 The gap addressed by CASTGUARD

NWP systems provide deterministic forecasts and, for ensemble products, multiple forecast members. Ensemble spread, member agreement, and forecast-cycle changes provide uncertainty evidence. CASTGUARD proposes to learn a calibrated relationship between issue-time forecast evidence and later forecast verification error.

| Existing forecast output | CASTGUARD reliability layer |
|---|---|
| What weather may happen? | How much should this specific forecast be trusted? |
| Forecast fields and ensemble members | Forecast reliability assessment |
| Spread and disagreement are evidence | Evidence is evaluated against historical forecast errors |
| User interprets the forecast | User receives probability/state, reasons, and provenance |

## 3.3 Differentiation must be demonstrated, not asserted

CASTGUARD must show whether its learned reliability score provides useful information beyond:
1. **Historical bust-rate baseline:** the observed bust frequency for the same lead-time bucket, calculated using training data only.
2. **Spread-only baseline:** a simple rule or statistical model using ensemble spread/disagreement only.
3. **LightGBM reliability model:** the proposed model using the agreed issue-time-safe feature set.

The team must not claim that LightGBM is better merely because it is more sophisticated. It must demonstrate comparative results on an untouched test period.

---

# 4. Scope and MVP Contract

## 4.1 Proposed MVP scope

The first working prototype should use:

| Dimension | MVP decision |
|---|---|
| Geography | One selected river basin or a clearly defined basin sub-region |
| Forecast provider | One product only for model training; GEFSv12 reforecast is the first candidate |
| Forecast variable | Precipitation / rainfall |
| Forecast value being evaluated | One explicitly defined statistic, proposed initially as ensemble-mean accumulated precipitation |
| Verification | One named dataset, with IMD daily gridded rainfall as the first candidate for an Indian basin |
| Target | Whether the chosen forecast statistic exceeds a predefined error threshold against the verification dataset |
| ML model | LightGBM |
| Baselines | Historical bust rate by lead-time bucket; ensemble-spread/disagreement baseline |
| Validation | Chronological train/validation/test split |
| Backend | One FastAPI scoring endpoint plus health endpoint |
| Frontend | One basin view, one forecast case detail panel, one reliability trajectory/evidence view |
| Demo mode | Historical replay first; no dependency on live ingestion |

The basin and exact data pairing are **not yet confirmed**. The team must select them only after checking geographic coverage, time alignment, and sample availability.

## 4.2 Explicitly out of MVP

These are stretch goals unless the core pipeline is completed early:
- multiple trained NWP providers;
- AIFS/IFS historical archive integration;
- real-time automated ingestion;
- full basin-wide operational coverage;
- direct flood probability modelling;
- river-level forecasting;
- a full database-backed history service;
- user-uploaded arbitrary datasets;
- advanced OOD detection;
- authentication for multiple user classes;
- complex alerting or notification workflows;
- production deployment or operational certification.

## 4.3 One-page MVP contract — must be completed before modelling

The team must fill and approve this contract:

| Required decision | Current state | Owner |
|---|---|---|
| Basin / sub-region | OPEN | Backend owner + Parinidhi |
| Forecast product/version | GEFSv12 reforecast candidate; verify exact files | Parinidhi + Backend owner |
| Variable | Precipitation candidate | Backend owner + Parinidhi |
| Forecast statistic | Proposed ensemble-mean accumulated precipitation | Backend owner |
| Forecast accumulation window | OPEN; must match verification window | Backend owner + Parinidhi |
| Verification dataset | IMD 0.25° daily gridded rainfall candidate | Parinidhi |
| Spatial matching method | OPEN: grid-cell, basin average, or sub-basin aggregation | Parinidhi + Backend owner |
| Error metric | OPEN; evaluate a suitable metric for rainfall distribution | Backend owner |
| Bust threshold | OPEN; set before final test inspection | Backend owner + Parinidhi |
| Lead-time buckets | OPEN; derived from available forecast archive | Backend owner |
| Minimum sample requirement | OPEN; report matched-case count and uncertainty | Backend owner |
| Evaluation success rule | OPEN; define before model comparison | Whole team |

No model training begins until the target definition and data pairing are written down.

---

# 5. Data Feasibility: First Go/No-Go Workstream

Data availability is the highest-priority technical risk. The team must run a small data-access spike before implementing the full ML pipeline.

## 5.1 Candidate source: NOAA GEFSv12 reforecast

**Verified external facts:**
- NOAA's GEFSv12 retrospective reforecast archive covers 2000–2019 and is available through AWS.
- The reforecast is not generated at every operational cycle: it is generally once daily from 00 UTC initial conditions.
- The standard reforecast provides five members; weekly reforecasts have eleven members and extend to longer lead times.
- NOAA's open-data listing states the data are publicly available.

**Implications:**
- This is a promising historical source for a first prototype.
- It is not identical to a complete archive of all operational GEFS cycles.
- Member count and lead-time availability must be read from the actual files and metadata, not hard-coded.
- The training scope must reflect the reforecast sampling design.
- The team must check whether the selected basin, variable, accumulation window, and lead times are present in the archive.

Sources: NOAA AWS registry and NOAA PSL archive notes.

## 5.2 Candidate verification source: IMD gridded daily rainfall

**Verified external facts:**
- IMD's 0.25° daily gridded rainfall product is documented for 1901–2024.
- The IMD product page describes 124 years of daily rainfall data in millimetres on a 135 × 129 grid.
- The Google Earth Engine catalogue describes daily accumulation ending at 08:30 IST and notes non-commercial availability/terms for that Earth Engine distribution.
- IMD's data page should be checked for the current download method and applicable terms.

**Implications:**
- IMD is a strong candidate for verification over an Indian basin.
- It is daily gridded rainfall, not a point gauge observation.
- Its 08:30 IST daily window must be aligned with the forecast accumulation window.
- The basin/grid intersection and spatial aggregation method must be documented.
- Access route, citation, and usage terms must be confirmed before publication or redistribution.

## 5.3 Candidate near-real-time source: NASA GPM IMERG

NASA documentation states:
- IMERG Early Run is designed for lower latency, approximately four hours.
- Late Run has longer latency and higher completeness.
- Final Run has the longest latency and is recommended when latency is not a concern, such as research.
- Products may represent rainfall rate or accumulation; units must be checked.

**MVP decision:** Do not add IMERG unless the IMD verification pairing fails or the team specifically needs a near-real-time observation demonstration. IMERG is a different precipitation product with its own uncertainty and processing characteristics; it is not automatically interchangeable with IMD.

## 5.4 ECMWF IFS and AIFS constraints

**ECMWF Open Data:**
- The Open Data service retains the most recent 12 forecast runs, approximately 2–3 days under its current four-cycle-per-day schedule.
- This is useful for current/recent forecast input, but not a substitute for a multi-year historical archive.

**AIFS archive:**
- ECMWF documentation says historical AIFS ENS data exist from July 2025 onwards.
- Archive access requires registration; access method and permissions should be confirmed.

**MVP decision:** IFS/AIFS are not critical training dependencies. They may be considered later as additional live/recent sources. If a source is outside the trained model's validated scope, CASTGUARD must return `ABSTAIN` for that source rather than pretend it has a validated probability.

## 5.5 Data-access spike — deliverables

Parinidhi leads source discovery and data preparation; the backend owner supports retrieval scripts and schema checks.

The spike must produce:

1. One small archived GEFSv12 sample for the selected region, variable, issue dates, and lead times.
2. One corresponding IMD rainfall sample for the same spatial and temporal support.
3. A successful forecast-to-observation matching script.
4. A sample count of matched cases.
5. Missingness statistics by forecast cycle, lead time, and region.
6. A short report documenting data format, units, timestamps, spatial resolution, access method, and terms.
7. A go/no-go recommendation.

**Go criteria:**
- The selected forecast field exists in the archive.
- The verification data cover the selected basin and dates.
- Forecast and observation accumulation windows can be aligned defensibly.
- A meaningful number of matched cases can be constructed.
- Provenance and processing can be reproduced.

**No-go / narrow-scope criteria:**
- Required forecast fields are absent.
- Verification coverage is unsuitable.
- Time/spatial alignment cannot be defended.
- Matched-case count is too small for the intended evaluation.

If the data spike fails, change the basin, lead time, product, or verification source before building the model. Do not hide the failure by manufacturing historical labels.

---

# 6. Rainfall Forecast-Bust Definition

This is a critical design decision and must be resolved before model training.

## 6.1 Define exactly what forecast is judged

For the MVP, the proposed target is:

**The ensemble-mean accumulated precipitation forecast** for a defined grid cell or basin aggregation, over a defined valid-time window and lead time.

This is a proposal, not a final decision. The team must compare whether ensemble mean is appropriate for the chosen rainfall product and target. Do not mix ensemble mean, control member, median, or a quantile within one label definition.

## 6.2 Define the verification value

The verification value must use the same:
- variable;
- units;
- accumulation duration;
- valid-time window;
- spatial support or aggregation method.

Example: if the forecast represents accumulated rainfall over a 24-hour window for a defined basin grid, the verification value must represent the corresponding 24-hour accumulation over the same support.

## 6.3 Avoid a naive absolute-error threshold

Rainfall is non-negative, highly skewed, and often contains many zero or low-rainfall cases alongside a small number of extreme events. A single raw absolute-error threshold can behave differently across dry and wet conditions.

Candidate target approaches to investigate:
- absolute error in millimetres with a domain-justified threshold;
- category-based forecast verification (for example, dry/light/moderate/heavy categories with predefined category boundaries);
- a hybrid rule that accounts for both absolute error and event category.

The team should choose one primary target for the MVP. Do not tune the target after examining the final test results.

## 6.4 Label-generation specification

For each case, record:
- forecast product/version;
- issue time;
- valid window;
- lead time;
- location/grid or basin aggregation;
- forecast statistic and value;
- verification source and value;
- error metric;
- threshold/category rule;
- bust label;
- target-definition version.

A generic absolute-error illustration is:

```python
error = abs(forecast_value - verification_value)
bust_label = int(error > predefined_threshold)
```

This is only a schematic example. The final threshold and metric must be chosen and justified for the selected rainfall target.

## 6.5 Class imbalance and temporal dependence

The team must expect that bust cases may be relatively uncommon and that nearby grid cells and consecutive forecast cycles may be correlated.

Controls:
- report positive and negative sample counts;
- use precision, recall, PR-AUC and Brier score, not accuracy alone;
- avoid treating correlated grid cells as fully independent evidence;
- use chronological splits;
- where feasible, keep contiguous time blocks together;
- report performance by lead-time bucket and event category if sample size permits.

---

# 7. Proposed Technical Architecture

## 7.1 MVP architecture

```text
NOAA GEFSv12 Reforecast Archive
              |
              v
     Data Retrieval / Parser
              |
              v
   Forecast Metadata + Raw Files
              |
              +----------------------------+
              |                            |
              v                            v
  Ensemble Feature Extraction       IMD Daily Rainfall
              |                      Verification Dataset
              |                            |
              v                            v
      Issue-Time-Safe Features      Time/Space Alignment
              |                            |
              +-------------+--------------+
                            |
                            v
                 Matched Historical Cases
                            |
                            v
                  Bust Label Generation
                            |
                            v
               Chronological Train/Val/Test
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
      Historical Rate   Spread-Only     LightGBM
        Baseline         Baseline       Reliability Model
             |              |              |
             +--------------+--------------+
                            |
                            v
                  Probability Calibration
                            |
                            v
                Input Quality / OOD Gate
                            |
                            v
                 Abstention + State Logic
                            |
                            v
                   FastAPI Score Endpoint
                            |
                            v
               Small React Dashboard / Replay
```

## 7.2 Model inputs and feature groups

Potential issue-time-safe features:

| Feature family | Example | Purpose |
|---|---|---|
| Ensemble centre | Mean, median | Represents central forecast |
| Spread | Standard deviation, interquartile range | Measures dispersion |
| Quantiles | Q10, Q25, Q50, Q75, Q90 | Represents distribution |
| Tail behaviour | Upper-tail separation | Highlights disagreement in heavy-rain outcomes |
| Member agreement | Fraction of members in a rainfall category | Measures consensus |
| Run-to-run stability | Difference from previous available forecast cycle | Measures forecast evolution |
| Lead time | Lead hours / lead bucket | Reliability may vary with horizon |
| Regime/context | Only variables available by issue time | Provides context |
| Data quality | Missing member/field flags | Prevents unsupported scoring |

Ensemble spread is an input feature, not the target and not the probability itself.

## 7.3 Issue-time causality

For a forecast issued at `t0`, live features may use only information available by `t0`.

Allowed:
- forecast fields available in the issued cycle;
- ensemble members available in the issued cycle;
- observations that were available by `t0`, if explicitly included and timestamped;
- metadata available by `t0`.

Not allowed as live features:
- later rainfall observations;
- future gauge readings;
- later forecast cycles;
- verification values that were not available at `t0`.

Later observations are used to create labels and evaluate historical cases only.

## 7.4 Model and safety chain

The deck's primary model is LightGBM. The request pipeline should apply controls in a documented order:

1. Validate product, version, schema, units, timestamps, and required fields.
2. Check missingness and input quality.
3. Check whether the product and features are within the model's validated scope.
4. Generate the issue-time-safe feature vector.
5. Run the LightGBM model.
6. Apply the separately fitted probability calibrator.
7. Apply abstention/state rules.
8. Return probability or abstention, evidence, reason codes, and provenance.
9. Log the assessment and all relevant version identifiers.

---

# 8. Model Strategy and Baselines

## 8.1 Primary model: LightGBM

LightGBM is a gradient-boosted decision-tree framework suitable for structured tabular features. It combines many decision trees to learn relationships between ensemble/forecast features and the historical bust label.

The MVP uses LightGBM because:
- the proposed inputs are structured tabular features;
- it is compatible with the deck's stated architecture;
- it can be trained and evaluated without building a sequence-learning pipeline;
- feature importance and error analysis can support interpretation, although they do not prove causality.

## 8.2 Baseline A: historical bust rate by lead time

For each lead-time bucket, calculate the bust frequency from the training period only. Use that frequency as the baseline probability for relevant test cases.

Do not calculate the baseline from the test set.

## 8.3 Baseline B: ensemble-spread-only

Build a simple baseline using ensemble spread/disagreement only. This can be:
- a simple threshold/ranking rule; or
- a small statistical model using only spread-derived features.

The exact baseline must be documented and fixed before final evaluation.

## 8.4 Probability calibration

Calibration is required because raw model scores are not automatically reliable probabilities.

Candidate methods:
- sigmoid / Platt calibration;
- isotonic regression.

Choose using validation data. Fit the calibrator separately from the final test period. Report Brier score and reliability diagrams on the untouched test period.

## 8.5 OOD and input-quality checks

For the MVP, implement robust **input-quality checks** first. Advanced OOD detection is a stretch goal unless the feature space and sample size justify it.

Minimum checks:
- unsupported provider/product/version;
- missing required features;
- invalid units or timestamps;
- incomplete ensemble;
- stale or duplicated cycle;
- feature values outside documented supported ranges.

If a case is outside scope, return `ABSTAIN`. Do not claim that a simple range check detects every novel weather regime.

## 8.6 State thresholds

Do not invent universal probability cut-offs.

Proposed process:
1. Use validation data to examine probability calibration and review burden.
2. Select a `CAUTION` threshold based on the intended human review rate and the cost of missed busts versus unnecessary review.
3. Define the no-elevated-signal region only within the validated scope.
4. Use `ABSTAIN` for unsupported or inadequate evidence regardless of the raw model score.
5. Freeze thresholds before final test evaluation.

UI label recommendation:
- `CAUTION`
- `NO ELEVATED BUST SIGNAL`
- `ABSTAIN`

An internal enum such as `TRUST` may be retained, but the user-facing label should not imply a guarantee.

## 8.7 Remove undefined confidence

Do not return a vague field such as `"confidence": "limited"` unless the team defines a measurable meaning and validation method. The MVP response should provide:
- calibrated `p_bust`, or null;
- state;
- evidence;
- reason codes;
- provenance;
- abstention flag.

---

# 9. Evaluation and Success Criteria

## 9.1 Evaluation split

Use chronological splits:
- earlier time block: training;
- subsequent time block: validation and calibration selection;
- latest untouched time block: final test.

The split boundaries must be documented. Do not randomly shuffle correlated time-series cases across all sets.

## 9.2 Required comparisons

Compare on the same untouched test cases:
1. historical bust-rate baseline;
2. spread-only baseline;
3. calibrated LightGBM model.

## 9.3 Metrics

| Metric | Use |
|---|---|
| PR-AUC | Useful when bust cases are relatively rare |
| Precision | Fraction of flagged cases that are actual busts |
| Recall | Fraction of actual busts detected |
| Brier score | Overall probabilistic accuracy |
| Reliability diagram | Visual probability calibration check |
| ROC-AUC | Secondary discrimination metric |
| Coverage | Fraction of cases for which the system issues a probability |
| Risk at coverage / review rate | Error/bust behaviour among cases the system chooses to score or flag |
| Sample counts | Required context for all reported metrics |

Report results by lead-time bucket where sample size permits. Do not over-interpret tiny subgroups.

## 9.4 Proposed success rule

The team must agree a numerical success rule after the data spike but before final test evaluation.

A defensible initial rule could be:

- LightGBM must be evaluated on the same untouched cases as both baselines.
- It must show improvement in at least one pre-selected primary metric (for example Brier score or PR-AUC) without unacceptable deterioration in the other.
- Calibration must be reported, not assumed.
- Sample count and uncertainty must be shown.
- If it does not outperform the baselines, report that honestly and explain what the experiment found.

Do not pick the metric after seeing which one makes the model look best.

---

# 10. MVP API Contract

## 10.1 Required endpoints

Only two endpoints are mandatory for the first demo:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Backend and model readiness |
| `POST` | `/api/v1/reliability/score` | Validate a case and return probability or abstention |

Stretch endpoints:
- `GET /api/v1/reliability/history`
- `GET /api/v1/products`
- `GET /api/v1/metadata`

## 10.2 Example request

```json
{
  "provider": "GEFS",
  "product": "GEFSv12_reforecast",
  "model_version": "recorded_source_version",
  "issue_time": "2026-11-01T00:00:00Z",
  "location_id": "selected_basin_grid_001",
  "variable": "precipitation",
  "lead_hours": 96,
  "valid_time_start": "2026-11-05T00:00:00Z",
  "valid_time_end": "2026-11-06T00:00:00Z",
  "forecast_statistic": "ensemble_mean",
  "forecast_value_mm": 0.0,
  "feature_values": {
    "ensemble_spread": 0.0,
    "q10": 0.0,
    "q50": 0.0,
    "q90": 0.0,
    "member_agreement": 0.0
  }
}
```

All numeric values above are placeholders, not observations or predictions.

## 10.3 Example scored response

```json
{
  "case_id": "example_case_001",
  "status": "CAUTION",
  "p_bust": null,
  "abstained": true,
  "target_definition_id": "rainfall_bust_definition_v1",
  "evidence": [
    {
      "code": "INPUT_OUTSIDE_VALIDATED_SCOPE",
      "description": "This product/version is not covered by the trained model."
    }
  ],
  "reason_codes": [
    "INPUT_OUTSIDE_VALIDATED_SCOPE"
  ],
  "provenance": {
    "provider": "GEFS",
    "product_version": "recorded_source_version",
    "issue_time": "2026-11-01T00:00:00Z",
    "model_artifact_version": "model_version",
    "feature_pipeline_version": "feature_version",
    "calibrator_version": "calibrator_version"
  }
}
```

This is an illustrative abstention response. In a scored response, `p_bust` must contain the calibrated model probability and `abstained` must be false. In an abstention response, `p_bust` must be null.

## 10.4 Contract rules

- Use Pydantic request and response models.
- Validate units, time windows, lead times, product/version, and feature schema.
- Use UTC ISO-8601 timestamps internally.
- Return explicit reason codes.
- Do not return a probability for unsupported products.
- Include source/model/feature/calibrator provenance.
- Never label `p_bust` as flood probability.
- Keep API schema versioned and share it with Aditya before frontend integration.

---

# 11. Frontend MVP

Aditya should build a deliberately small interface that demonstrates the core decision-support loop.

Required screens/components:
1. Selected basin/region and forecast case.
2. Forecast provider, product, issue time, valid window, and lead time.
3. Reliability status: CAUTION / NO ELEVATED BUST SIGNAL / ABSTAIN.
4. `P(BUST)` only when a valid calibrated probability is returned.
5. Evidence panel showing the strongest available features/reasons.
6. Source/provenance panel.
7. A simple reliability history/trajectory if historical replay data supports it.
8. Persistent advisory note: this is not flood probability or an official warning.

Stretch:
- multi-provider comparison;
- broad basin map;
- live refresh;
- complex chart filters;
- user accounts and alert subscriptions.

The demo should make the flood workflow visible by showing that a CAUTION assessment triggers additional human review of rainfall guidance before hydrological interpretation.

---

# 12. Team Responsibilities and Work Packages

The team ownership below follows the agreed division. Every member owns deliverables and must report blockers early.

## 12.1 Backend and System Architecture — Project Owner / You

**Primary objective:** Own the backend foundation and integrate the data, model, safety controls, and frontend contract.

### MVP tasks
1. Confirm the MVP contract with Parinidhi and the team.
2. Create the repository and Python environment.
3. Create FastAPI application and `/health` endpoint.
4. Define Pydantic schemas and versioned API contract.
5. Create the data-ingestion/parser interface for the selected GEFS files.
6. Implement forecast/verification alignment with Parinidhi's dataset.
7. Implement issue-time-safe feature extraction.
8. Implement bust-label generation only after the target is approved.
9. Train/evaluate or integrate the LightGBM pipeline.
10. Implement the historical-rate and spread-only baselines.
11. Integrate probability calibration.
12. Implement input-quality checks and abstention.
13. Implement state mapping and reason-code output.
14. Build `/reliability/score`.
15. Write API and integration tests.
16. Provide sample request/response payloads and OpenAPI docs to Aditya.

### Stretch tasks
- database persistence;
- automated live ingestion;
- history endpoint;
- advanced OOD detection;
- deployment hardening.

### Deliverables
- runnable FastAPI backend;
- approved API contract;
- reproducible feature/inference pipeline;
- baseline and model evaluation output;
- calibration/abstention behaviour;
- tests and run instructions.

### Workload control
The backend owner must not personally become the owner of all dataset research, frontend design, security review, and presentation preparation. Those remain with their assigned members. The backend owner integrates against agreed contracts.

## 12.2 UI/UX and Frontend — Aditya

**Primary objective:** Deliver the small dashboard that makes a reliability assessment understandable.

### MVP tasks
1. Review the problem statement and this plan.
2. Create a simple dashboard wireframe.
3. Build React + TypeScript app.
4. Display selected basin/forecast case.
5. Display status and probability correctly.
6. Display evidence, reason codes, and provenance.
7. Implement one map/region visual if basin geometry is available.
8. Integrate the single scoring endpoint.
9. Implement loading, error, empty, and abstention states.
10. Add the advisory boundary and responsive layout.

### Stretch tasks
- multi-provider comparisons;
- extensive map layers;
- complex charts;
- authentication and user preferences.

### Deliverables
- wireframe;
- working dashboard;
- API integration;
- frontend setup instructions.

## 12.3 PPT, Presentation and Project Narrative — Shubham

**Primary objective:** Ensure the project is explained accurately and the demo claims match what is actually built.

### MVP tasks
1. Maintain the project explanation and updated PPT.
2. Explain the gap between forecast output and forecast reliability.
3. Explain `P(BUST)` correctly.
4. Show the basin workflow: rainfall forecast → reliability review → gauge/hydrological cross-check by a human.
5. Maintain architecture and data-flow diagrams.
6. Collect verified screenshots and test evidence.
7. Prepare demo narration and likely judge questions.
8. Document limitations and data sources.
9. Remove any unsupported performance or deployment claims.

### Deliverables
- updated PPT;
- demo script;
- architecture/data-flow diagram;
- evidence-backed implementation summary;
- references and limitations.

## 12.4 Security and Feature Planning — Priyanshu

**Primary objective:** Provide a focused security review and keep feature planning aligned with the MVP.

### MVP tasks
1. Review API inputs and upload/data ingestion attack surfaces.
2. Define safe configuration and secret handling.
3. Review file validation and dependency risks.
4. Define CORS and basic API rate-limit recommendations if exposed.
5. Check error responses and logs for secret leakage.
6. Review data provenance and integrity controls.
7. Prepare a lightweight threat model.
8. Review advisory wording and misleading-output risks.
9. Prioritize features as MVP or stretch.

### Stretch tasks
- full authentication/authorization;
- advanced audit system;
- production security hardening;
- extensive threat monitoring.

### Deliverables
- concise threat model;
- security checklist;
- remediation list;
- feature-priority recommendations.

## 12.5 Historical Dataset Collection and Preparation — Parinidhi

**Primary objective:** Prove data availability and prepare a reproducible matched dataset.

### MVP tasks
1. Identify and confirm the selected basin boundary/region.
2. Inspect the GEFSv12 reforecast archive for the required precipitation fields.
3. Record actual member counts, issue cycles, lead times, units, and file formats.
4. Inspect the IMD daily rainfall product and access route.
5. Check spatial coverage of the basin.
6. Determine whether forecast and observation accumulation windows can be aligned.
7. Prepare a small matched sample before bulk processing.
8. Report matched-case count and missingness.
9. Preserve raw files and create cleaned copies separately.
10. Prepare a data dictionary and provenance record.
11. Coordinate the bust definition with the backend owner.
12. Prepare the reproducible train/validation/test time split.

### Deliverables
- data-source inventory;
- small raw sample references;
- matched sample dataset;
- data dictionary;
- missingness/quality report;
- source/licence notes;
- reproducible processing notes.

### Important boundary
Parinidhi owns dataset discovery and preparation. The backend owner owns the application integration and API implementation. The two must agree on the schema before large-scale processing.

---

# 13. Team Handoffs and Integration Contracts

| Handoff | Owner | Recipient | Required artefact |
|---|---|---|---|
| Basin and source inventory | Parinidhi | Backend owner | Source notes, coverage, sample file |
| Matched forecast/observation sample | Parinidhi | Backend owner | Dataset + data dictionary + quality report |
| Bust target definition | Backend owner + Parinidhi | Whole team | Versioned target specification |
| API contract | Backend owner | Aditya | Pydantic schema, OpenAPI, sample JSON |
| Security review | Priyanshu | Backend owner + Aditya | Checklist and remediation items |
| Verified technical progress | All members | Shubham | Screenshots, tests, limitations |
| Frontend integration issues | Aditya | Backend owner | Reproducible API/UI issue list |
| Model evaluation | Backend owner | Shubham + team | Baseline comparison and calibration results |

No member should independently change shared field names, status labels, units, target definitions, or API response semantics.

---

# 14. Execution Roadmap with Relative Checkpoints

The exact hackathon deadline was not included in the review material. Therefore, this plan uses relative checkpoints rather than inventing calendar dates. The team should convert these into actual dates once the deadline is confirmed.

## Checkpoint 0 — Kickoff and scope agreement

**Owners:** All; coordination by backend owner.

Tasks:
- select basin;
- select precipitation variable;
- approve candidate forecast and verification products;
- define target statistic;
- define data schema;
- agree MVP exclusions.

**Go/no-go:** The scope is written and all owners agree.

## Checkpoint 1 — Data-access spike (first priority)

**Owners:** Parinidhi + backend owner.

Tasks:
- download/inspect a small GEFS sample;
- download/inspect corresponding IMD rainfall;
- align a small set of cases;
- report matched count, missingness, time and spatial alignment.

**Go/no-go:** A defensible matched sample can be constructed.

If not, revise the data pairing or narrow the region before model work.

## Checkpoint 2 — Historical replay

**Owners:** Backend owner + Parinidhi.

Tasks:
- make the parser reproducible;
- generate issue-time-safe features;
- create target labels;
- produce chronological splits;
- save a replay report.

**Go/no-go:** Another team member can reproduce the same sample and labels from the documented inputs.

## Checkpoint 3 — Baseline and model evaluation

**Owner:** Backend owner.

Tasks:
- historical-rate baseline;
- spread-only baseline;
- LightGBM model;
- calibration;
- final test evaluation.

**Go/no-go:** Results are comparable, sample counts are visible, and claims are evidence-based.

If LightGBM does not beat a baseline, report it honestly. The prototype can still demonstrate the pipeline and its limitations.

## Checkpoint 4 — API and dashboard integration

**Owners:** Backend owner + Aditya; Priyanshu reviews security.

Tasks:
- score endpoint;
- frontend connection;
- evidence/provenance display;
- abstention/error states;
- end-to-end test.

**Go/no-go:** A historical case can be selected, scored, and explained in the dashboard.

## Checkpoint 5 — Demo and presentation freeze

**Owners:** Shubham + all members.

Tasks:
- clean setup and reproducible run;
- final screenshots;
- demo script;
- limitations and sources;
- final verification of claims.

**Go/no-go:** The demo works from a documented clean start and no unsupported claims remain.

---

# 15. Fallback Demo Strategy

The fallback must preserve honesty while still demonstrating engineering quality.

## Level A — Real matched data available

Demonstrate:
- selected historical GEFS forecast;
- aligned IMD verification;
- computed target label;
- historical replay;
- baseline and model comparison;
- reliability assessment with provenance.

## Level B — Real data available but sample too small for model claims

Demonstrate:
- real data ingestion and validation;
- temporal/spatial matching;
- sample count and missingness;
- abstention due to insufficient evidence;
- API and dashboard behaviour.

Do not claim model skill.

## Level C — Real source access fails

Use clearly labelled sample/synthetic fixtures only to demonstrate:
- schema validation;
- data-quality rejection;
- unsupported-source abstention;
- provenance display;
- API and UI behaviour.

Every screen and output must label the data as `SAMPLE / SYNTHETIC — NOT REAL FORECAST PERFORMANCE`. Do not train a model on synthetic fixtures and present its metrics as evidence of real forecast skill.

---

# 16. Proposed Repository Structure

```text
CASTGUARD/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── health.py
│   │   │   │   └── reliability.py
│   │   │   └── schemas/
│   │   │       ├── request.py
│   │   │       └── response.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── logging.py
│   │   ├── services/
│   │   │   ├── ingestion.py
│   │   │   ├── alignment.py
│   │   │   ├── features.py
│   │   │   └── reliability.py
│   │   ├── ml/
│   │   │   ├── model_loader.py
│   │   │   ├── predict.py
│   │   │   ├── calibrate.py
│   │   │   ├── baselines.py
│   │   │   └── quality_checks.py
│   │   └── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
├── data/
│   ├── raw/              # not committed unless size/licence permits
│   ├── interim/
│   ├── processed/
│   └── sample/           # labelled sample fixtures only
├── model_training/
│   ├── notebooks/
│   ├── scripts/
│   └── reports/
├── docs/
│   ├── MVP_CONTRACT.md
│   ├── DATA_DICTIONARY.md
│   ├── TARGET_DEFINITION.md
│   ├── API_CONTRACT.md
│   └── DEMO_RUNBOOK.md
├── .gitignore
└── README.md
```

This is a proposed MVP structure. Do not create every folder before it is needed. Keep raw data separate and do not commit large restricted datasets or secrets.

---

# 17. Minimum Testing Checklist

## Data and alignment
- [ ] Forecast issue time and valid time parsed correctly.
- [ ] Lead time calculated correctly.
- [ ] Forecast and verification accumulation windows match.
- [ ] Units are consistent.
- [ ] Basin/grid spatial mapping is documented.
- [ ] Missing cycles/members are detected.
- [ ] Duplicate and stale records are detected.
- [ ] Raw source files remain unchanged.
- [ ] Future observations are not used as live features.

## Labels and evaluation
- [ ] Forecast statistic is defined.
- [ ] Bust metric and threshold are versioned.
- [ ] Label counts and class balance are reported.
- [ ] Chronological split is reproducible.
- [ ] Correlated samples are not randomly scattered across splits.
- [ ] Baselines use training data only.
- [ ] Calibration uses validation data only.
- [ ] Final test is untouched until evaluation.
- [ ] Metrics include sample counts.

## API
- [ ] Health endpoint works.
- [ ] Valid score request works.
- [ ] Unsupported product returns abstention.
- [ ] Missing fields return clear validation errors.
- [ ] Invalid units/timestamps are rejected.
- [ ] `p_bust` is null when abstaining.
- [ ] `p_bust` is calibrated for scored cases.
- [ ] Provenance fields are present.
- [ ] No secrets leak through errors/logs.

## Frontend
- [ ] Status labels are accurate.
- [ ] No flood probability is displayed.
- [ ] No probability is displayed for abstention.
- [ ] Evidence and provenance are visible.
- [ ] Loading/error/empty states work.
- [ ] Sample/synthetic fixtures are clearly labelled.
- [ ] Advisory boundary is visible.

---

# 18. Risk Register

| Risk | Impact | Mitigation | Owner |
|---|---|---|---|
| GEFS field/lead availability does not fit selected basin/target | MVP data pipeline blocked | Inspect actual files in the first data spike | Parinidhi |
| IMD daily window does not align with forecast accumulation | Invalid labels | Define common accumulation window and spatial support before labels | Parinidhi + backend owner |
| Too few matched cases | Unreliable model evaluation | Narrow scope, report sample size, use pipeline-only fallback if necessary | Backend owner + Parinidhi |
| Bust label is poorly defined | Model learns an arbitrary target | Freeze forecast statistic, metric, threshold and target version | Backend owner + Parinidhi |
| Rare bust cases and autocorrelation | Inflated or unstable metrics | Chronological blocks, PR-AUC, counts, subgroup caution | Backend owner |
| Model fails to beat baselines | Differentiation not demonstrated | Report result honestly; analyse failure; do not overclaim | Backend owner |
| ECMWF archive access is unavailable | Multi-source extension delayed | GEFS-only trained MVP; unsupported source abstains | Backend owner |
| OOD detector gives false assurance | Unsafe confidence | Basic quality checks first; describe OOD limits | Backend owner + Priyanshu |
| Backend workload bottleneck | Integration delayed | Explicit handoffs and MVP-only scope | Project owner |
| UI implies flood probability | Misleading demo | API/UI naming rules and review by Shubham/Priy seeking | Aditya + Shubham |
| Synthetic data mistaken for real performance | Misleading claims | Persistent SAMPLE/SYNTHETIC labels and no skill claims | Shubham |

---

# 19. Security and Data Governance Minimum

For the hackathon prototype:
- keep secrets in environment variables;
- commit `.env.example`, never real credentials;
- validate file formats and input sizes if file upload is added;
- do not execute uploaded files;
- validate schema, units, timestamps, and numeric ranges;
- restrict CORS to the frontend origin when deployed;
- avoid exposing internal paths and stack traces;
- record source and processing provenance;
- check dataset terms before redistributing raw files;
- keep raw, processed, and sample data separate.

Full authentication, role management, advanced audit infrastructure, and production hardening are stretch goals unless required by the deployment environment.

---

# 20. Definition of Done

The MVP is complete only when:

1. The basin, product, variable, forecast statistic, verification source, and bust definition are documented.
2. A reproducible historical sample has been aligned, or the fallback mode is explicitly declared.
3. The baseline comparison is implemented.
4. The model is evaluated with chronological splits if sufficient real data exists.
5. Calibration and abstention are tested.
6. The scoring API returns probability or abstention with reasons and provenance.
7. The dashboard accurately explains the result.
8. Synthetic fixtures, if used, are clearly labelled.
9. The complete demo can be replayed from documented instructions.
10. PPT claims match the actual implementation and measured evidence.

---

# 21. Immediate Team Action List

## Whole team
- [ ] Approve the revised MVP scope.
- [ ] Select one basin.
- [ ] Confirm the first variable and forecast statistic.
- [ ] Approve the target-definition workflow.
- [ ] Confirm the hackathon deadline and convert relative checkpoints into dates.

## Parinidhi
- [ ] Inspect GEFSv12 archive availability for precipitation fields and required lead times.
- [ ] Inspect IMD 0.25° daily rainfall access and coverage.
- [ ] Produce a small matched sample.
- [ ] Report matched-case count, missingness, time alignment, spatial alignment, and terms.

## Backend owner
- [ ] Draft `MVP_CONTRACT.md`.
- [ ] Draft the canonical data schema.
- [ ] Create the FastAPI skeleton and health endpoint.
- [ ] Build a minimal data parser/alignment prototype after sample data arrives.

## Aditya
- [ ] Create a one-screen dashboard wireframe.
- [ ] Review the proposed API response.
- [ ] Identify the minimum fields needed for the reliability view.

## Priyanshu
- [ ] Prepare the lightweight threat model.
- [ ] Review data ingestion and API validation risks.
- [ ] Mark features as MVP or stretch.

## Shubham
- [ ] Update the narrative to show the rainfall-reliability-to-human-review workflow.
- [ ] Prepare an accurate demo explanation of `P(BUST)`.
- [ ] Maintain a list of claims that require measured evidence.

---

# 22. References and Verified Data Notes

## Project source
- CASTGUARD six-slide submission presentation supplied by the team: `CASTGUARD_HexArk_v2 final 2026.pdf`.

## NOAA GEFS
1. NOAA Open Data Registry, **NOAA Global Ensemble Forecast System (GEFS) Re-forecast**: https://registry.opendata.aws/noaa-gefs-reforecast/
   - Describes GEFSv12 reforecasts for 2000–2019, daily 00 UTC initial conditions, standard five-member reforecast and weekly eleven-member reforecast.
2. NOAA Physical Sciences Laboratory, **GEFS Reforecast Version 2 download page**: https://psl.noaa.gov/forecasts/reforecast2/download.html
   - Notes GEFSv12 reforecasts spanning 2000–2019 are available through AWS.

## ECMWF
3. ECMWF, **Open Data**: https://www.ecmwf.int/en/forecasts/datasets/open-data
   - Describes a rolling archive of the latest 12 forecast runs, approximately 2–3 days.
4. ECMWF, **AIFS Machine Learning Data**: https://www.ecmwf.int/en/forecasts/datasets/aifs-machine-learning-data
   - States historical AIFS ENS data are available from July 2025 and archive access requires registration.
5. ECMWF, **Access to archive datasets**: https://www.ecmwf.int/en/forecasts/access-forecasts/access-archive-datasets
   - Describes archive access routes and access conditions.

## IMD rainfall
6. IMD Pune, **Yearly Gridded Rainfall (0.25 × 0.25 degree) data**: https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html
   - Describes the 1901–2024 daily gridded rainfall archive, 0.25° resolution, units in millimetres, and grid layout.
7. Google Earth Engine Data Catalog, **IMD Daily Gridded Rainfall**: https://developers.google.com/earth-engine/datasets/catalog/IMD_RAINFALL
   - Describes daily accumulation ending at 08:30 IST and the catalogue's non-commercial terms.

## NASA GPM
8. NASA Global Precipitation Measurement Mission, **IMERG**: https://gpm.nasa.gov/data/imerg
   - Describes Early, Late, and Final Run products and their differing latency/use cases.
9. NASA GPM, **Data FAQ**: https://gpm.nasa.gov/data/faq
   - Provides further detail on IMERG processing latency.

## Source-of-truth rules
- The submitted presentation defines the original project concept and primary LightGBM architecture.
- This revised plan narrows the first implementation based on feasibility and review findings.
- External data documentation supports availability statements but does not prove that the selected basin has enough matched cases.
- Every data source, target definition, threshold, model result, and product version must be traceable.
- Any implementation proposal in this document must be confirmed by the team before it becomes a frozen design decision.

---

# 23. Final Project Definition

**CASTGUARD is a provenance-aware forecast-reliability intelligence layer for river-basin flood early-warning workflows. For a defined forecast product, location, variable, and lead time, it uses issue-time-safe forecast and ensemble evidence to estimate the probability that the selected forecast statistic exceeds a pre-defined verification-error threshold. It compares its LightGBM model with simple baselines, calibrates probabilities, checks input quality, abstains when evidence is insufficient, and returns a reliability state with reasons and provenance. It helps human forecasters identify which rainfall guidance deserves additional scrutiny before hydrological interpretation. It does not issue a new weather forecast, predict flood probability, or replace official warnings.**

**The immediate team goal is not to build every planned feature. It is to prove one narrow, reproducible, data-grounded workflow and demonstrate its value honestly.**
