# CASTGUARD — Master Project & Team Execution Document

**Project:** CASTGUARD — Forecast Reliability Intelligence  
**Hackathon:** Paradigm Shift Hackathon 2026 · IEEE Student Branch, JGEC  
**Problem Statement:** Real-Time Multi-Source Flood Early Warning for River Basins  
**Problem Statement ID:** ZONE 011  
**Theme:** Disaster Management / AI  
**Category:** Software Development  
**Team:** HexArk  
**Institution:** MCKV Institute of Engineering  
**Document purpose:** Shared technical blueprint, implementation plan, ownership matrix, and integration reference for all team members.

> **Core message:** “Know when the forecast cannot be trusted.”

---

## 1. Executive Summary

CASTGUARD is a **forecast-reliability intelligence layer** designed to support river-basin flood early-warning workflows. It consumes selected outputs from existing Numerical Weather Prediction (NWP) systems and estimates whether a defined forecast is likely to exceed a predefined, variable-specific error threshold.

CASTGUARD answers:

- **Where** is the forecast being evaluated? (region/grid cell)
- **When** is it valid, and at what forecast lead time?
- **How likely** is the defined forecast to fail its verification threshold? (`P(BUST)`)
- **Why** is the reliability assessment being made, and how strong is the available evidence?

It produces a reliability state:

- **TRUST** — no elevated forecast-bust signal detected within the model's validated scope; normal expert review still applies.
- **CAUTION** — elevated or conditional bust risk; the forecast should be reviewed alongside other evidence.
- **ABSTAIN** — do not publish a reliability probability because inputs are incomplete, out of scope, unfamiliar, or insufficient.

**Critical scope boundary:** `P(BUST)` is the probability that a specified weather forecast exceeds its defined error threshold. It is **not** the probability of flooding, a rainfall forecast, a river-level forecast, or an official flood warning. CASTGUARD does not replace NWP providers, hydrological models, river gauges, official agencies, forecasters, or emergency instructions.

For the river-basin use case, CASTGUARD helps a forecaster identify which multi-source rainfall guidance should be double-checked first. For example, if a 96-hour upper-basin rainfall forecast shows strong ensemble disagreement and a declining reliability trajectory, CASTGUARD may return `CAUTION`; the forecaster can then cross-check upstream gauges and hydrological analysis before taking an advisory decision.

This is a **research prototype**. No production readiness, independent certification, measured skill, adoption, lives-saved, or operational-impact claim is made by the presentation.

---

## 2. Problem Statement and Motivation

### 2.1 Official problem statement

**“Real-Time Multi-Source Flood Early Warning for River basins.”**

River-basin flood early warning depends on several sources of information: meteorological forecasts, rainfall observations, upstream and local river gauges, hydrological analysis, and official warnings. A key operational challenge is deciding how much confidence to place in forecast guidance at a particular location and lead time.

### 2.2 The specific gap CASTGUARD addresses

Existing NWP products can provide deterministic forecasts and ensemble members. Ensemble spread, member agreement, and forecast evolution provide useful uncertainty evidence, but users may still lack a direct, calibrated estimate of whether a particular forecast product is likely to exceed a defined error threshold at a specific location, variable, and lead time.

CASTGUARD focuses on this missing **forecast reliability signal**.

| Existing forecast system | CASTGUARD |
|---|---|
| “What may happen?” | “How much should we trust this forecast?” |
| Produces forecast fields and ensemble guidance | Evaluates the reliability of a defined forecast |
| Ensemble spread is available as evidence | Converts issue-time-safe evidence into an estimated `P(BUST)` |
| Forecast is interpreted by domain experts | Adds TRUST / CAUTION / ABSTAIN and reasons for review |

### 2.3 Why this matters for flood early warning

Rainfall guidance over an upstream or upper-basin region can influence subsequent hydrological analysis and preparedness decisions. If one forecast source or lead time is less reliable than another, a forecaster should know where additional scrutiny may be useful.

CASTGUARD is intended to prioritize that scrutiny. It is an **advisory decision-support component**, not an automated warning authority.

---

## 3. Project Objectives

1. Ingest selected, versioned, multi-source NWP forecast products.
2. Extract forecast and ensemble features available at the forecast issue time.
3. Build a reproducible dataset linking issued forecasts to later verification outcomes.
4. Train a model to estimate forecast-bust probability for a defined product, location, variable, and lead time.
5. Screen incomplete, invalid, or unfamiliar inputs before model scoring.
6. Calibrate probability outputs using separate validation data.
7. Abstain when evidence is insufficient or outside the model's validated scope.
8. Return a structured API response with probability, state, evidence, provenance, and reason codes.
9. Display reliability information clearly in a map/dashboard interface.
10. Evaluate the system using time-aware validation and probability-quality metrics.

---

## 4. Scope: What CASTGUARD Does and Does Not Do

### In scope

- Forecast reliability estimation.
- Multi-source NWP product comparison and provenance.
- Ensemble-derived reliability features.
- Location × variable × lead-time scoring.
- Forecast verification and error-label generation.
- Out-of-distribution (OOD) and input-quality checks.
- Probability calibration and abstention.
- API, dashboard, map, trajectory, and audit/provenance output.

### Out of scope for the current prototype

- Issuing a new meteorological forecast.
- Predicting flood probability directly.
- Replacing rainfall-runoff or hydrodynamic models.
- Replacing river gauges or official warning systems.
- Automatically issuing public flood warnings or evacuation instructions.
- Claiming operational-grade accuracy without independent evaluation.

**Do not confuse these targets:**

| Target | Meaning | Is it CASTGUARD's primary target? |
|---|---|---|
| Rainfall forecast | Future rainfall amount or intensity | No; consumed from an upstream forecast provider |
| River level/discharge forecast | Expected river level or flow | No; may be used by the wider flood workflow |
| Flood probability | Probability that flooding occurs | No |
| Forecast-bust probability (`P(BUST)`) | Probability that a defined forecast exceeds its error threshold | **Yes** |

---

## 5. Proposed Technical Architecture

The presentation specifies the following implementation stack:

- **Backend:** Python, FastAPI
- **Data processing:** NumPy, pandas
- **ML utilities:** scikit-learn
- **Primary reliability model:** LightGBM
- **Frontend:** React, TypeScript
- **Map:** Leaflet
- **Charts:** Chart.js

### 5.1 End-to-end pipeline

```text
Selected NWP Products
(GEFS / ECMWF IFS / AIFS ENS / relevant IMD products)
             |
             v
1. NWP Ingestion + Product/Version Metadata
             |
             v
2. Forecast & Ensemble Feature Extraction
   - spread and standard deviation
   - quantiles and tail behaviour
   - member agreement/disagreement
   - run-to-run stability
             |
             v
3. Issue-Time-Safe Feature Pipeline
   - valid-time and lead-time alignment
   - region/grid-cell mapping
   - regime context
   - missingness and quality flags
             |
             v
4. LightGBM Reliability Model
   - estimates P(BUST)
   - product x location x variable x lead time
             |
             v
5. OOD + Input-Quality Screening
             |
             v
6. Probability Calibration + Abstention
             |
             v
7. Dynamic Reliability State
   - TRUST / CAUTION / ABSTAIN
   - short reliability trajectory
             |
             v
8. FastAPI + Dashboard
   - evidence, provenance, reason codes
   - map, charts, filters, history
```

### 5.2 Data inputs

The presentation identifies these as examples of upstream forecast sources:

- **GEFS** — Global Ensemble Forecast System.
- **ECMWF IFS** — Integrated Forecasting System.
- **AIFS ENS** — ECMWF Artificial Intelligence Forecasting System ensemble products.
- **IMD products** — relevant India Meteorological Department forecast products.

The exact products, variables, spatial resolution, update cycles, access methods, and licensing/usage conditions must be selected and documented before implementation. Do not assume every source provides identical fields or ensemble-member counts.

For each input, preserve at least:

- Provider and product name.
- Product/model version.
- Forecast cycle / issue time (`t0`).
- Valid time.
- Forecast lead time.
- Variable and units.
- Spatial reference / grid information.
- Ensemble member identifier, where applicable.
- Ingestion timestamp.
- Missingness and quality status.
- Original source/file reference.

### 5.3 Forecast and ensemble features

Potential features consistent with the presentation include:

| Feature family | Examples | Why it may help |
|---|---|---|
| Spread | Member standard deviation, interquartile range | Measures ensemble dispersion |
| Quantiles | Median, upper/lower quantiles | Describes ensemble distribution |
| Tail behaviour | Extreme-member values, upper-tail separation | Highlights disagreement in extremes |
| Member agreement | Fraction of members above/below a threshold; sign agreement | Measures consensus |
| Run-to-run stability | Change between successive forecast cycles | Detects forecast instability |
| Lead-time context | Forecast horizon / lead-time bucket | Reliability can degrade with lead time |
| Regime context | Relevant large-scale or local weather-regime descriptors | Helps distinguish familiar from unfamiliar conditions |
| Input quality | Missing members, missing fields, stale cycle flags | Prevents unsupported scoring |

**Important:** Ensemble spread is supporting evidence; it is not itself `P(BUST)`. The model learns the relationship between issue-time features and later forecast errors from historical verified cases.

### 5.4 Defining the forecast-bust target

Before training, the team must define exactly what counts as a “bust”.

A training record should identify:

- Forecast provider/product and version.
- Forecast issue time (`t0`).
- Location/grid cell or basin sub-region.
- Forecast variable (for example, precipitation).
- Forecast lead time and valid window.
- Forecast value or ensemble summary being evaluated.
- Verification observation or accepted reference.
- Error metric and threshold for that variable/product.
- Binary label: `1` if the error exceeds the predefined threshold, otherwise `0`.

A generic example (not a project-approved threshold):

```text
absolute_error = abs(forecast_value - verified_value)
bust_label = 1 if absolute_error > predefined_threshold else 0
```

The threshold must be chosen with domain reasoning and documented per variable/product. Do not choose a threshold after looking at the test results.

### 5.5 Issue-time causality — mandatory rule

For a forecast issued at time `t0`, the live reliability score may use only information available by `t0`.

- Forecast fields and ensemble members available at `t0`: allowed.
- Observations available by `t0`: allowed if relevant and recorded.
- Later gauge observations or later verification: **not allowed** as live prediction features.
- Later observations: used only to create training labels and evaluate historical forecasts.

This prevents data leakage and makes historical replay realistic.

---

## 6. Machine Learning and Reliability Methods

### 6.1 Primary model: LightGBM

The submitted architecture names **LightGBM** as the primary reliability model.

LightGBM is a gradient-boosted decision-tree framework. It builds a sequence of decision trees, where later trees improve on errors made by earlier trees. It is suitable for structured/tabular features such as ensemble spread, quantiles, member agreement, lead time, and quality indicators.

**Model input:** issue-time-safe feature vector for a defined forecast product × location × variable × lead time.  
**Model output:** raw estimate of the probability that the forecast exceeds its defined error threshold (`P(BUST)`).

The output is not automatically trustworthy merely because it is between 0 and 1. It must be calibrated and evaluated on untouched time periods.

### 6.2 Probability calibration

Calibration checks whether predicted probabilities correspond to observed frequencies. For example, among cases assigned a probability near 0.70, approximately 70% should meet the defined bust condition over a sufficiently large, representative evaluation sample.

Possible methods to evaluate include:

- Sigmoid / Platt calibration.
- Isotonic regression.

The team should choose a method based on validation data, not assume one in advance. Calibration must be fitted on data separate from the final test period.

### 6.3 OOD screening

Out-of-distribution (OOD) screening checks whether a new input is substantially different from the conditions represented in the training data.

Possible signals:

- Feature ranges outside training support.
- Unseen provider/product versions.
- Unusual combinations of ensemble features.
- Large shifts in missingness or input distributions.

OOD detection cannot guarantee that every unfamiliar regime will be detected. It is a guardrail, not proof of safety.

### 6.4 Input-quality screening

Before scoring, validate:

- Required fields are present.
- Units and variable names are recognized.
- Forecast cycle and valid time are consistent.
- Required ensemble members/fields are sufficiently complete.
- Data are not stale or duplicated.
- Product/version is supported.
- Coordinates and grid mapping are valid.

### 6.5 Abstention

If input quality is inadequate, the product/version is unsupported, OOD evidence is high, or the model lacks sufficient validation support, return `ABSTAIN` rather than a misleading probability.

### 6.6 Reliability state

The state is evaluated per location × variable × lead time and may evolve across forecast cycles.

- `TRUST`: no elevated bust signal detected within validated scope.
- `CAUTION`: elevated or conditional bust risk; additional review is recommended.
- `ABSTAIN`: probability withheld because the evidence is inadequate or out of scope.

The numeric cut-offs for TRUST and CAUTION must be selected through validation and documented. They are not specified in the presentation and must not be invented as established thresholds.

### 6.7 Why LightGBM is the first implementation choice

The presentation explicitly specifies LightGBM. It is also practical for a short prototype because the feature set is structured/tabular and it does not require building a sequence-learning pipeline from scratch.

Other models such as XGBoost, CatBoost, Random Forest, or neural networks may be used as experimental baselines only if time and data allow. They should not silently replace the architecture's stated primary model. A comparison should use the same time-based data split and metrics.

---

## 7. Historical Data and Dataset Work

Historical data is essential because a supervised reliability model needs examples of forecasts that were issued in the past and their later verification outcomes.

### 7.1 Required dataset categories

1. **Archived NWP forecasts:** forecast fields and ensemble members, with product/version and issue-time metadata.
2. **Verification observations:** trusted observations or reference datasets for the relevant variable, location, and valid time.
3. **Spatial metadata:** basin boundary, grid mapping, sub-basin or station mapping.
4. **Optional contextual data:** upstream gauge observations or regime descriptors, provided their availability at issue time is respected.

### 7.2 Suggested canonical record

A row may represent one forecast case for a product, location, variable, lead time, and valid window. If the source is gridded, define the grid-cell or aggregation strategy clearly.

```text
case_id
provider
product
model_version
issue_time_utc
valid_time_start_utc
valid_time_end_utc
lead_hours
location_id
latitude
longitude
variable
unit
forecast_value_or_feature_reference
ensemble_member_count
ensemble_features
verification_source
verification_value
error_metric
error_value
bust_threshold
bust_label
ingested_at_utc
quality_status
```

The exact schema may be normalized across tables/files, but the fields and lineage must remain recoverable.

### 7.3 Dataset quality rules

- Keep timestamps in UTC internally.
- Record units and conversions explicitly.
- Preserve raw source data; create cleaned/derived datasets separately.
- Detect duplicates, missing cycles, missing members, and invalid values.
- Never fill missing values without recording the method and missingness flag.
- Keep product versions separate or explicitly version-aware.
- Ensure forecast and verification refer to the same valid time and spatial support.
- Split by time: train on earlier periods, validate on later periods, test on the latest untouched period.
- Avoid random row splitting when nearby rows or forecast cycles are temporally related.

### 7.4 Data limitations

The team must confirm that archived forecasts and suitable verification data are actually accessible for the chosen basin, variables, and period. If a data source is unavailable, document the limitation and narrow the prototype scope. Synthetic data may be used to test software plumbing, but it must never be presented as real-world model performance.

---

## 8. Evaluation Plan

Do not report accuracy alone. A model can have high accuracy while failing to identify rare forecast busts or producing poorly calibrated probabilities.

Recommended evaluation:

| Metric | What it measures |
|---|---|
| Precision | Of the cases flagged as busts, how many were busts? |
| Recall | Of all actual busts, how many did the model identify? |
| F1-score | Balance of precision and recall |
| PR-AUC | Ranking performance when bust cases are relatively rare |
| ROC-AUC | General discrimination ability; interpret alongside PR-AUC |
| Brier score | Mean squared error of probabilistic predictions |
| Reliability diagram | Whether predicted probabilities match observed frequencies |
| Calibration error | Summary of probability calibration quality |
| Coverage vs. risk | How often the system scores rather than abstains, and the error rate among scored cases |

Report metrics separately by:

- Forecast lead-time bucket.
- Variable.
- Region/basin sub-region.
- Provider/product/version.
- Relevant weather regime, if sample size supports it.

Use a final untouched test period. Include confidence intervals or sample counts where feasible. If the dataset is too small, state that limitation.

---

## 9. Backend and API Design

### 9.1 Backend responsibility

The backend is the integration point between data ingestion, feature engineering, ML inference, safety checks, storage, and the frontend. It should expose stable, documented API contracts.

### 9.2 Suggested backend modules

```text
castguard/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   ├── forecasts.py
│   │   │   ├── reliability.py
│   │   │   └── datasets.py
│   │   └── schemas/
│   │       ├── forecast.py
│   │       ├── reliability.py
│   │       └── common.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── services/
│   │   ├── ingestion_service.py
│   │   ├── feature_service.py
│   │   ├── verification_service.py
│   │   ├── reliability_service.py
│   │   └── provenance_service.py
│   ├── ml/
│   │   ├── model_loader.py
│   │   ├── predict.py
│   │   ├── calibrator.py
│   │   ├── ood.py
│   │   └── artifacts/
│   ├── data/
│   │   ├── repositories/
│   │   └── validators/
│   └── tests/
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
├── notebooks/
├── scripts/
├── model_training/
├── docs/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

This is a proposed starting structure, not a claim that these files already exist. Adjust it with the team as implementation proceeds.

### 9.3 Suggested API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Service and model availability |
| `GET` | `/api/v1/products` | Supported forecast products/versions |
| `POST` | `/api/v1/reliability/score` | Validate input and return reliability assessment |
| `GET` | `/api/v1/reliability/{case_id}` | Retrieve a stored assessment |
| `GET` | `/api/v1/reliability/history` | Retrieve trajectory/history for filters |
| `POST` | `/api/v1/datasets/validate` | Validate an uploaded/selected dataset |
| `GET` | `/api/v1/metadata` | Schema, supported variables, units, model version |

Endpoint names are proposed and may be revised, but the team must agree on one contract before frontend integration.

### 9.4 Example request

```json
{
  "provider": "GEFS",
  "product": "selected_ensemble_product",
  "model_version": "recorded_version",
  "issue_time": "2026-11-01T00:00:00Z",
  "location_id": "basin_grid_001",
  "variable": "precipitation",
  "lead_hours": 96,
  "valid_time_start": "2026-11-05T00:00:00Z",
  "valid_time_end": "2026-11-06T00:00:00Z",
  "ensemble_features": {
    "spread": 0.0,
    "q50": 0.0,
    "q90": 0.0,
    "member_agreement": 0.0
  }
}
```

Values above are placeholders for schema illustration, not real forecast values.

### 9.5 Example response

```json
{
  "case_id": "case_example_001",
  "status": "CAUTION",
  "p_bust": 0.0,
  "confidence": "limited",
  "target": {
    "provider": "GEFS",
    "product": "selected_ensemble_product",
    "location_id": "basin_grid_001",
    "variable": "precipitation",
    "lead_hours": 96,
    "bust_definition_id": "precip_threshold_v1"
  },
  "evidence": [
    {
      "code": "ENSEMBLE_DISAGREEMENT",
      "description": "Ensemble members show elevated disagreement."
    }
  ],
  "reason_codes": ["ENSEMBLE_DISAGREEMENT"],
  "provenance": {
    "issue_time": "2026-11-01T00:00:00Z",
    "model_version": "castguard-model-version",
    "feature_pipeline_version": "feature-pipeline-version",
    "calibrator_version": "calibrator-version"
  },
  "abstained": false
}
```

`p_bust: 0.0` is a placeholder, not a prediction. A real response must contain a model-produced calibrated probability or `null` when abstaining. The API must validate status/probability consistency.

### 9.6 API contract rules

- Use Pydantic request/response models.
- Validate units, timestamps, supported product versions, and required fields.
- Use UTC ISO-8601 timestamps.
- Return explicit reason codes for validation failures and abstention.
- Do not expose secrets or internal file paths.
- Include model, feature-pipeline, and calibrator versions.
- Keep API schemas stable and documented for the frontend.
- Add tests for valid, invalid, incomplete, stale, and unsupported inputs.

---

## 10. Frontend and Dashboard Plan

The frontend should make the reliability signal understandable without implying that it is a flood warning.

### Suggested dashboard sections

1. **Overview:** selected basin, latest forecast issue time, data freshness, service status.
2. **Map:** basin/grid-cell view with TRUST, CAUTION, and ABSTAIN states.
3. **Reliability detail:** `P(BUST)`, provider, product, variable, lead time, valid window.
4. **Evidence panel:** ensemble disagreement, spread/quantiles, run-to-run stability, quality flags.
5. **Trajectory:** reliability state across forecast cycles.
6. **Source comparison:** side-by-side reliability assessments for supported products.
7. **Provenance:** model version, product version, issue time, feature-pipeline version.
8. **Limitations/advisory notice:** explicit statement that CASTGUARD does not predict flood probability or issue official warnings.

### UX rules

- Never label `P(BUST)` as “Flood Probability”.
- Do not show a probability when the backend returns `ABSTAIN`.
- Distinguish missing data from low risk.
- Show valid time and lead time, not just issue time.
- Provide an explanation for every state.
- Use accessible colors plus text labels/icons; never rely on color alone.
- Display source and model-version provenance.

---

## 11. Team Roles and Individual Work Packages

The following ownership reflects the team's agreed division. Each member owns their work package but must follow shared interface and documentation standards.

### 11.1 Backend & System Architecture — Project Owner / You

**Primary ownership:** Build the core backend structure and integrate the complete system from data ingestion to API delivery.

Tasks:

1. Create the repository structure and Python environment.
2. Establish configuration, environment-variable handling, logging, and error handling.
3. Define the API contract with Pydantic.
4. Implement FastAPI application setup and health/status endpoints.
5. Build ingestion interfaces for selected NWP data sources.
6. Coordinate with Parinidhi on dataset schemas and data handoff.
7. Implement timestamp, variable, unit, spatial, and input-quality validation.
8. Build the issue-time-safe feature pipeline with pandas/NumPy.
9. Integrate the LightGBM model loader and inference service.
10. Integrate calibration, OOD checks, and abstention logic.
11. Implement reliability-state mapping and evidence/reason-code generation.
12. Store/retrieve forecast cases, assessments, and provenance using the selected database.
13. Write unit, integration, and API tests.
14. Provide API documentation and sample payloads to Aditya.
15. Integrate frontend, security, and dataset modules.
16. Prepare deployment configuration, environment templates, and reproducible run instructions.

**Deliverables:**

- Backend repository and documented folder structure.
- Working FastAPI service.
- Versioned API schemas and OpenAPI documentation.
- Feature/inference/calibration/OOD/abstention integration.
- Database schema/repository layer, if persistence is implemented.
- Test suite and integration guide.
- Deployment/run instructions.

**Dependencies:** Parinidhi's verified dataset; LightGBM model artifact/training interface; Priyanshu's security requirements; Aditya's frontend API needs.

### 11.2 UI/UX Design and Frontend — Aditya

**Primary ownership:** Design and implement the user-facing CASTGUARD dashboard.

Tasks:

1. Review the problem statement, PPT, and this document.
2. Create dashboard wireframes and a consistent design system.
3. Build the React + TypeScript frontend.
4. Implement basin/map visualization using Leaflet.
5. Build reliability cards for TRUST, CAUTION, and ABSTAIN.
6. Display `P(BUST)` only when the backend provides a valid probability.
7. Create evidence, reason-code, provenance, and trajectory panels.
8. Build lead-time, variable, provider, product, and location filters.
9. Use Chart.js for appropriate trend and comparison charts.
10. Integrate the backend API using the agreed request/response schema.
11. Implement loading, empty, error, stale-data, and abstention states.
12. Ensure responsive layout and accessible labels.
13. Avoid UI language that implies CASTGUARD is an official flood-warning system.

**Deliverables:**

- Wireframes/design references.
- React + TypeScript frontend.
- Leaflet map and Chart.js visualizations.
- API integration.
- Responsive dashboard.
- Frontend run/build instructions.

**Dependencies:** Backend API contract and sample JSON; agreed basin/grid metadata; security and UI review.

### 11.3 PPT, Documentation and Project Presentation — Shubham

**Primary ownership:** Maintain the project narrative and presentation materials so that they accurately reflect the implemented system.

Tasks:

1. Understand the problem statement and CASTGUARD's exact scope.
2. Maintain the project PPT and presentation script.
3. Explain the gap between NWP forecast output and forecast reliability.
4. Explain `P(BUST)` correctly as forecast-error probability, not flood probability.
5. Explain the LightGBM, calibration, OOD, and abstention pipeline at an appropriate level.
6. Maintain architecture diagrams, data-flow diagrams, and workflow diagrams.
7. Document real-world use cases and the advisory boundary.
8. Collect implementation screenshots and verified demo evidence from the team.
9. Keep claims aligned with actual implementation and evaluation.
10. Track limitations, assumptions, data sources, and references.
11. Prepare judge-facing answers and a concise demo narrative.

**Deliverables:**

- Updated PPT.
- Presentation/demo script.
- Architecture and workflow diagrams.
- Project explanation and FAQ.
- Source/reference list.
- Evidence-backed implementation summary.

**Dependencies:** Verified technical updates from all members. Do not claim unmeasured accuracy, production deployment, or operational impact.

### 11.4 Security Architecture and Feature Planning — Priyanshu

**Primary ownership:** Define security controls and help plan features that are feasible, safe, and aligned with the project scope.

Tasks:

1. Review the backend architecture and identify attack surfaces.
2. Define authentication and authorization needs for the prototype.
3. Specify safe handling of uploaded datasets and external data files.
4. Define file type, size, schema, and content validation rules.
5. Review API input validation, rate limiting, CORS, and error exposure.
6. Ensure secrets are stored in environment variables and excluded from Git.
7. Define database access controls and backup considerations if a database is used.
8. Review dependency and configuration risks.
9. Define audit logging and provenance requirements.
10. Identify data-integrity risks, malicious files, and untrusted external inputs.
11. Propose advanced features only after the core reliability pipeline works.
12. Review the dashboard's advisory language and prevent misleading warning claims.
13. Prepare a security checklist and report unresolved risks.

**Deliverables:**

- Threat model / attack-surface notes.
- API and data security checklist.
- Authentication/authorization recommendation.
- Secure configuration guidance.
- Feature-priority list.
- Security review findings and remediation tasks.

**Dependencies:** Backend design and API routes; frontend upload/interaction requirements; data ingestion approach.

### 11.5 Historical Dataset Collection and Preparation — Parinidhi

**Primary ownership:** Collect, document, validate, and prepare historical data needed to train and evaluate the forecast-reliability model.

Tasks:

1. Identify accessible historical NWP forecast archives for the selected basin/region.
2. Identify suitable verification observations for the forecast variable(s).
3. Collect product names, versions, issue times, valid times, lead times, units, and spatial metadata.
4. Identify relevant river-basin boundaries, grid cells, and station mappings.
5. Preserve raw downloaded data without overwriting it.
6. Clean and standardize timestamps, units, coordinates, and variable names.
7. Detect missing cycles, missing members, duplicates, and invalid values.
8. Align each forecast with the correct verification observation and valid-time window.
9. Coordinate with the backend owner to finalize the canonical dataset schema.
10. Create forecast-bust labels only after the error metric and threshold are agreed.
11. Record the source, retrieval date, licence/usage terms, and processing steps.
12. Produce a data dictionary and data-quality report.
13. Create time-based train/validation/test splits, or provide a reproducible split specification.
14. Flag data gaps and insufficient sample sizes instead of silently filling them.

**Deliverables:**

- Source inventory and data-access notes.
- Raw data archive references.
- Cleaned/processed dataset.
- Data dictionary and schema.
- Verification/label-generation notes.
- Data-quality report.
- Reproducible train/validation/test split.

**Dependencies:** Agreed basin, variable, forecast products, bust definition, and backend dataset schema.

---

## 12. Team Integration and Handoffs

| Handoff | From | To | Required output |
|---|---|---|---|
| Dataset schema and cleaned data | Parinidhi | Backend owner | Documented data files, data dictionary, quality report |
| Bust target definition | Backend owner + Parinidhi | ML pipeline | Agreed variable-specific error metric and threshold |
| API contract | Backend owner | Aditya | Pydantic schema, endpoint list, sample request/response |
| Security requirements | Priyanshu | Backend owner + Aditya | Security checklist and required controls |
| Verified implementation status | All members | Shubham | Actual screenshots, features, limitations, test evidence |
| Frontend integration feedback | Aditya | Backend owner | API gaps, errors, required fields |
| Model evaluation results | Backend/ML owner | Shubham + team | Time-split metrics, calibration plots, limitations |

### Integration rule

No member should independently invent field names, status values, units, probability meanings, or API formats. Shared contracts must be agreed and versioned.

---

## 13. Priority-Based Execution Roadmap

### Phase 0 — Scope and contract freeze

- Confirm the selected basin/region.
- Select the first forecast variable and product(s).
- Define the forecast-bust error metric and threshold.
- Agree the canonical dataset and API schemas.
- Confirm what data can actually be accessed.

**Exit criteria:** A written scope, data schema, target definition, and API contract.

### Phase 1 — Data and backend foundation

- Parinidhi begins source inventory and historical data acquisition.
- Backend owner creates the repository, FastAPI app, schemas, configuration, logging, and health endpoint.
- Priyanshu reviews security basics.
- Aditya prepares initial wireframes.
- Shubham updates the technical narrative to match the agreed scope.

**Exit criteria:** Backend runs locally; sample data passes schema validation; frontend design is ready for API integration.

### Phase 2 — Dataset and feature pipeline

- Clean and align archived forecast and verification data.
- Generate issue-time-safe features.
- Generate forecast-bust labels using the agreed definition.
- Add data-quality and missingness checks.
- Produce a time-based split.

**Exit criteria:** Reproducible dataset and feature pipeline with a data-quality report.

### Phase 3 — Model and reliability controls

- Train the LightGBM baseline.
- Evaluate by lead time, variable, and region where data supports it.
- Fit probability calibration on separate validation data.
- Add OOD and input-quality screening.
- Implement abstention and state mapping.
- Record model and pipeline versions.

**Exit criteria:** Reproducible inference artifact, calibration/evaluation report, and documented abstention rules.

### Phase 4 — API, dashboard and integration

- Expose scoring and history endpoints.
- Connect React frontend to the backend.
- Add map, evidence, trajectory, and provenance panels.
- Test normal, invalid, missing, stale, and OOD scenarios.
- Complete security review.

**Exit criteria:** End-to-end local demo using traceable data and a stable API contract.

### Phase 5 — Validation and demo readiness

- Replay historical cases using issue-time constraints.
- Verify no future-data leakage.
- Evaluate probability calibration and abstention coverage.
- Test provider/version changes and missing-input cases.
- Prepare screenshots, diagrams, demo script, and limitations.
- Re-run the demo from a clean setup using documented instructions.

**Exit criteria:** Reproducible demo, honest evaluation report, and complete project documentation.

---

## 14. Testing Checklist

### Data tests
- [ ] Timestamp parsing and UTC normalization.
- [ ] Correct issue-time/valid-time/lead-time relationship.
- [ ] Unit and variable validation.
- [ ] Missing member and missing field handling.
- [ ] Duplicate and stale-cycle detection.
- [ ] Forecast/verification spatial and temporal alignment.
- [ ] No future observation used as a live feature.

### ML tests
- [ ] Training and test periods are time-separated.
- [ ] Bust threshold is documented before final testing.
- [ ] Calibration fitted separately from final test data.
- [ ] Metrics reported by lead time where possible.
- [ ] OOD and missing-input cases tested.
- [ ] Abstention behaviour tested.
- [ ] Model artifact and feature schema versions recorded.

### API tests
- [ ] Health endpoint.
- [ ] Valid reliability request.
- [ ] Invalid timestamp and unsupported variable.
- [ ] Unsupported product/version.
- [ ] Missing required field.
- [ ] Incomplete ensemble input.
- [ ] OOD input.
- [ ] Abstention response.
- [ ] Probability/status consistency.
- [ ] No secret leakage in errors or logs.

### Frontend tests
- [ ] TRUST, CAUTION, ABSTAIN render correctly.
- [ ] No probability shown for ABSTAIN.
- [ ] Map filters and detail panel work.
- [ ] Charts show correct units and lead times.
- [ ] Loading, error, stale, and empty states work.
- [ ] Advisory disclaimer is visible.

---

## 15. Risk Register and Controls

| Risk | Why it matters | Control |
|---|---|---|
| Lead-time degradation | Reliability can vary with forecast horizon | Lead-aware features and separate horizon evaluation |
| Rare/unfamiliar weather regimes | Historical training data may not represent new conditions | OOD screening; document limitations; abstain when needed |
| Missing or late input | Incomplete cycles can produce misleading scores | Input-quality rules and abstention |
| Poor calibration | A probability can mislead if it does not match observed frequency | Separate calibration data and untouched test evaluation |
| Provider/model changes | New versions may shift feature distributions | Version tracking and drift monitoring |
| Verification arrives later | Later observations can leak future information | Use later observations only for labels/evaluation |
| Insufficient historical archive | Model cannot be validated robustly | Narrow scope; report sample limits; do not invent performance |
| Misinterpreted output | Users may mistake P(BUST) for flood probability | Explicit labels, evidence, and advisory disclaimer |

### Per-request control chain

1. Validate product/version and input quality.
2. Check OOD / unfamiliar-input signals.
3. Generate issue-time-safe features.
4. Run the reliability model.
5. Apply the calibrated probability mapping.
6. Apply abstention and state rules.
7. Return evidence, reason codes, and provenance.
8. Log the request and software/model versions.

---

## 16. Suggested Database Entities

The final database technology and schema are to be chosen by the backend owner after considering data volume and deployment constraints. A relational design could include:

- `forecast_products` — provider, product, model version, supported variables.
- `forecast_runs` — issue time, ingestion time, source reference, run status.
- `forecast_cases` — location, variable, lead time, valid window, forecast reference.
- `verification_observations` — observation source, time, location, value, quality.
- `bust_labels` — error metric, threshold, error value, label, definition version.
- `reliability_assessments` — probability, state, confidence, reason codes.
- `model_versions` — artifact version, training window, feature schema, calibrator.
- `provenance_logs` — source lineage and processing metadata.

Do not store a model probability without the target definition and model/version provenance needed to interpret it.

---

## 17. Repository and Collaboration Rules

1. Keep `main` stable; use feature branches for individual work.
2. Use descriptive commit messages.
3. Never commit `.env`, API keys, credentials, private tokens, or large raw datasets.
4. Commit `.env.example` with placeholder variable names only.
5. Keep raw data separate from processed data.
6. Document dataset source and licence/usage terms.
7. Do not change shared API schemas without notifying the backend owner and frontend owner.
8. Add tests for new backend behaviour.
9. Keep README setup instructions current.
10. Do not claim a feature is complete until it has been run and verified.
11. Keep demo data clearly labelled as sample, synthetic, or historical.
12. Track unresolved tasks and blockers in a shared issue board.

---

## 18. Definition of Done

A feature is complete only when:

- Its purpose and owner are clear.
- Inputs, outputs, and assumptions are documented.
- It follows the agreed data/API contract.
- It handles invalid or missing inputs safely.
- Tests or a reproducible manual verification are available.
- It does not violate issue-time causality.
- Its limitations are stated.
- It is integrated with the relevant team component.
- Shubham has enough verified information to describe it accurately.

---

## 19. Immediate Action Items

### All members — first coordination meeting
- [ ] Read the presentation and this document.
- [ ] Confirm the exact basin/region for the first prototype.
- [ ] Agree on the first variable (likely precipitation if the available NWP/verification data supports it).
- [ ] Select the first NWP product/version based on actual data access.
- [ ] Agree on the forecast-bust error metric and threshold.
- [ ] Freeze the first dataset schema and API response contract.
- [ ] Create a shared task board with owner, status, deadline, and blocker.

### Backend owner
- [ ] Create repository and backend skeleton.
- [ ] Draft Pydantic schemas and OpenAPI contract.
- [ ] Define data ingestion interface and feature schema.

### Aditya
- [ ] Prepare dashboard wireframe and map interaction plan.
- [ ] Review proposed API response and identify UI-required fields.

### Shubham
- [ ] Maintain a one-page project explanation and presentation script.
- [ ] Ensure all diagrams and claims preserve the forecast-reliability scope.

### Priyanshu
- [ ] Prepare a lightweight threat model and security checklist.
- [ ] Review upload, API, secret-management, and database risks.

### Parinidhi
- [ ] Prepare a source inventory for archived forecasts and verification data.
- [ ] Confirm actual availability, coverage, time range, format, and usage terms.
- [ ] Share a sample data file and proposed data dictionary before collecting at scale.

---

## 20. References and Source-of-Truth Rules

### Primary project source

- **CASTGUARD_HexArk_v2 final 2026.pdf** — six-slide submission deck supplied by the team. This document follows its stated project scope, architecture, implementation stack, risk controls, impact framing, and research positioning.

### Research references listed in the presentation

1. Cahill et al. (2024), “Errors of Opportunity: Using Neural Networks to Predict Errors in GEFS on S2S Time Scales,” *Weather and Forecasting*, 39(12), 1817–1831. DOI: `10.1175/WAF-D-23-0125.1`.
2. Scher & Messori (2018), “Predicting weather forecast uncertainty with machine learning,” *Quarterly Journal of the Royal Meteorological Society*, 144(717), 2830–2841. DOI: `10.1002/qj.3410`.
3. Vannitsem et al. (2021), “Statistical postprocessing for weather forecasts: review, challenges and avenues in a big data world,” *Bulletin of the American Meteorological Society*, 102(3), E681–E699. DOI: `10.1175/BAMS-D-19-0308.1`.
4. Asch et al. (2026), “Rigorous uncertainty quantification of probabilistic AI weather forecasts with conformal prediction,” arXiv preprint `2606.19642` (preprint; not peer-reviewed, as identified in the presentation).

### Source-of-truth rules

- The submission deck defines the project's core concept and stated architecture.
- This MD file turns that concept into proposed implementation tasks and team handoffs.
- Any proposed schema, endpoint, folder, database entity, or execution phase in this document is an implementation recommendation, not a claim that it already exists.
- If implementation decisions change, update this document and notify all owners.
- Do not introduce unsupported accuracy, deployment, certification, or impact claims.

---

## 21. Final Project Definition

**CASTGUARD is a provenance-aware forecast reliability intelligence layer for river-basin flood early-warning workflows. It uses issue-time-safe features from selected multi-source NWP products and a LightGBM-based reliability model to estimate the probability that a defined forecast exceeds a variable-specific error threshold. It screens unfamiliar or incomplete inputs, calibrates probabilities, abstains when evidence is inadequate, and returns TRUST / CAUTION / ABSTAIN with supporting evidence and provenance. It helps human forecasters decide which forecast guidance to scrutinize first; it does not issue a new weather forecast, predict flood probability, or replace official warning systems.**

**The team's immediate objective is to build a reproducible, data-grounded prototype with a clear dataset definition, validated API contract, honest evaluation, and integrated dashboard.**
