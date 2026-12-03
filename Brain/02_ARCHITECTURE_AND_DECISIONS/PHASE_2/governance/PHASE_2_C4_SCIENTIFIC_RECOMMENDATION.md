# CASTGUARD — Phase 2 C4 Scientific Investigation & Recommendation

**Decision ID:** `C4` — Bust Target Mathematical Definition & Approved Numeric Threshold ($\tau$)  
**Investigation Date:** `2026-12-02`  
**Decision Status:** **`OPEN`** *(Scientific analysis & reproducible selection protocol completed; engineering does NOT freeze or invent $\tau$ without Project Owner approval.)*  
**Preserved Baseline Constraints:** `C1 = Option A` (GEFSv12 Reforecast, `2000–2019`, `00 UTC`, `5` members), `C2 = Option A` (Lead Days `1–9`, lossless `03:00–03:00 UTC`), `C3 = Option A` (Indian mainland `4,964` grid cells, `0.25°`), strict `t <= t0` causality, `P(BUST) != P(FLOOD)`.

---

## 1. Scientific Investigation Across Candidate Bust Targets (`T1`, `T2`, `T3`)

Let $F(t_0, k, s) = \frac{1}{5}\sum_{m \in \{c00,p01..p04\}} F^{(m)}(t_0, k, s)$ denote the approved GEFSv12 Reforecast core ensemble mean (`mm/day`), $O(t_0, k, s)$ denote the offline verification rainfall (`mm/day` on IMD `0.25°` `03:00–03:00 UTC`), and $E = F - O$.

### Candidate `T1`: Symmetric Fixed Absolute Error Bust ($|F - O| > \tau$)

- **Mathematical Definition:** $Y_{T1}(t_0, k, s) = \mathbb{I}(|F - O| > \tau)$, where $\tau > 0\text{ mm/day}$.
- **Scientific Meaning:** Probability that ensemble-mean forecast error exceeds magnitude $\tau$ in *either* overprediction ($F \gg O$) or underprediction ($O \gg F$).
- **Suitability for Precipitation Forecasts:** High conceptual clarity for a general-purpose **"Forecast Reliability"** layer (*"Know when the forecast cannot be trusted"*). Matches `abs_error_mean_mm` in verified Phase 0 [matched_cases.csv](file:///D:/Jalpaiguri%20Hackathon/data/processed/phase0/matched_cases.csv).
- **Underprediction & Overprediction Implications:** Penalizes false-wet storms (e.g., Phase 0 case `20190710T00Z__L01__lat27.00_lon090.50`: $F = 240.29\text{ mm}$, $O = 90.15\text{ mm}$, $E = +150.14\text{ mm}$) symmetrically alongside missed extremes (e.g., `20190708T00Z__L03__lat25.25_lon091.25`: $F = 73.26\text{ mm}$, $O = 374.26\text{ mm}$, $E = -301.00\text{ mm}$).
- **Rainfall Magnitude Dependence:** Right-skewed precipitation variance causes $|F - O|$ to scale with forecast/observed intensity; fixed $\tau$ yields very rare positive events ($Y = 1$) during dry/pre-monsoon spells and semi-arid West Rajasthan compared with heavy monsoon core belts (Western Ghats, Meghalaya, Konkan).
- **False Positive & False Negative Implications:** False positives (`CAUTION` when $|E| \le \tau$) create mild analyst fatigue; false negatives (`TRUST` when $|E| > \tau$) fail to flag extreme timing/intensity misses—especially dangerous if an underprediction bust coincides with heavy rain.
- **Data Requirements:** Offline $F$ (`c00..p04`) and $O$ (`indYYYY_rfp25.nc`, `03:00–03:00 UTC`) across multiple monsoon seasons (`2000–2019`).
- **Forecast Lead Dependence:** With invariant $\tau$, $P(|F - O| > \tau)$ naturally rises from Lead Day `1` to Lead Day `9` as atmospheric error grows, surfacing honest skill decay.
- **Limitations:** Conflates phantom overprediction with missed extreme rainfall into one pooled score; extreme dry-regime class sparsity under large fixed $\tau$.

### Candidate `T2`: Asymmetric Underprediction Bust ($O - F > \tau$)

- **Mathematical Definition:** $Y_{T2}(t_0, k, s) = \mathbb{I}(O - F > \tau)$ *(optionally gated with observed intensity floor $O \ge R_{\min}$)*.
- **Scientific Meaning:** Forecast significantly *underpredicted* realized rainfall (*"false dry confidence"*).
- **Suitability for Precipitation Forecasts:** Tailored to flood-preparedness screening where missed heavy rain poses greater operational hazard than false alarms, **but** diverges from symmetric forecast unreliability semantics.
- **Underprediction & Overprediction Implications:** Captures missed deluges cleanly, but explicitly assigns **$Y_{T2} = 0$ (NO BUST)** to huge overpredictions (e.g., forecasting `240.29 mm` when `90.15 mm` fell). If `CASTGUARD` outputs `TRUST ("NO ELEVATED BUST SIGNAL")` when a forecast is wrong by $+150\text{ mm}$, hydrologists relying on forecast accuracy lose trust in the system.
- **Rainfall Magnitude Dependence:** Physically bounded below by $-F$: zero-rain days ($O = 0$) can never produce $Y_{T2} = 1$, forcing $P(Y_{T2} = 1 \mid \text{dry } O) = 0$.
- **False Positive & False Negative Implications:** Lower prevalence overall relative to `T1` at identical $\tau$; zero penalty for severe false-wet forecast busts unless separately surfaced.
- **Data Requirements:** Same offline $(F, O)$ pairs; requires care that IDW smoothing over sparse IMD gauges (`Pai et al., 2014`) damps localized convective $O$ spikes, undercounting true point-scale underprediction.
- **Forecast Lead Dependence:** Increases with lead time, though wet biases at longer leads may mask extreme missed events.
- **Limitations:** Blind to severe false-wet busts; narrower operational scope than CASTGUARD's core promise (*"Know when the forecast cannot be trusted"*).

### Candidate `T3`: Regime-Normalized or Dual-Head Error Target

- **Mathematical Definition:** Either (a) Regime-normalized single target $Y_{T3\text{norm}} = \mathbb{I}(|F - O| > \max(\tau_{\min},\; c \cdot q_p(O_{\text{train}}(s))))$ calibrated on pre-split climatology quantiles, or (b) **Dual-Head Target** $(Y_{\text{abs}} = \mathbb{I}(|F - O| > \tau_{\text{abs}}),\; Y_{\text{under}} = \mathbb{I}(O - F > \tau_{\text{under}}))$ reporting separate $P(\text{BUST}_{\text{abs}})$ and directional underprediction risk.
- **Scientific Meaning:** Normalized $\tau(s)$ stabilizes rare-event base rates across diverse Indian climate zones; Dual-Head preserves general reliability *and* separates missed-extreme asymmetry without conflating signals.
- **Suitability for Precipitation Forecasts:** Dual-Head (`T3b`) directly solves the `T1` vs `T2` conflict; spatially varying normalization (`T3a`) handles India's $>10\times$ monsoon rainfall gradient but weakens single physical threshold interpretability (`mm/day`).
- **Underprediction & Overprediction Implications:** `T3b` preserves accountability for *both* $+150\text{ mm}$ false-wet alarms and $-301\text{ mm}$ missed deluges while giving forecasters clarity on directional tail risk.
- **Rainfall Magnitude Dependence:** `T3a` explicitly normalizes local wet-day climatology; `T3b` retains uniform physical `mm/day` meaning across India.
- **False Positive & False Negative Implications:** Higher model/calibration maintenance (`2` calibrated heads in `T3b`), requiring strict joint OOD and calibration evaluation.
- **Data Requirements:** Multi-year `2000–2019` IMD climatology strictly partitioned prior to calibration/test splits (`2000–2013` train only if `T3a` uses quantiles).
- **Forecast Lead Dependence:** Keeping $\tau$ lead-invariant (`k = 1..9`) preserves honest lead-horizon degradation signaling (`2.5_error_threshold_contract.md`).
- **Limitations:** Higher cognitive and governance complexity; must not derive spatial normalizers using full `2000–2019` test years (leakage ban).

---

## 2. Why Numeric $\tau$ Cannot Be Frozen Today (Evidence Gate)

- **Sample Non-Sufficiency:** The only locally available empirical dataset (`matched_cases.csv`) spans **`12` correlated forecast events** (`3` consecutive days `2019-07-08..10` × `4` leads) from **one single July 2019 monsoon spell** over IDW-smoothed grids.
- **Anti-Leakage Prohibition:** Deriving or tuning $\tau$ by examining Phase 0 residuals (`7.41–12.52 mm` cell MAE; `301 mm` Meghalaya outlier) or future test-set ROC/PR performance invalidates out-of-sample probability calibration.
- **Governance Mandate:** Therefore, **engineering does NOT invent or hardcode a numeric $\tau$**. **`C4` MUST remain `OPEN`** until the Project Owner freezes $\tau$ using an independent domain-policy decision prior to held-out label generation.

---

## 3. Reproducible Methodology to Select & Freeze `C4` Without Leakage

1. **Step 1 — Policy Target Choice:** Project Owner selects target structure: **Recommendation: Dual-Head Fixed Threshold (`T3b` = primary symmetric `T1` $|F - O| > \tau$ paired with secondary diagnostic underprediction head $O - F > \tau$)**, or **Primary Symmetric `T1`** kept **lead-invariant across Days `1–9`**.
2. **Step 2 — Pre-Label Domain Anchoring (`Zero Model Peeking`):** Ground candidate $\tau$ values in pre-existing operational meteorological categories (e.g., IMD daily rainfall intensity scales) rather than post-hoc error optimization.
3. **Step 3 — Training-Fold Prevalence Audit Only (Post-`C5` Ingestion):** Once multi-year `2000–2019` ingestion is cleared (`C5`), compute unconditional positive class prevalence $P(Y = 1)$ *strictly on early training years* (e.g., `2000–2012`), stratified by season/region/lead, **never looking at `2014–2019` validation/test folds**.
4. **Step 4 — Formal Owner Freeze & Causal Separation:** Record frozen formula and $\tau$ in `C4`; verify inference pipeline (`t <= t0`) never reads $O$ and test splits maintain a $\ge 9$-day purge gap.
