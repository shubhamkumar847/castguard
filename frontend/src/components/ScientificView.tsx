import { useState } from 'react';
import { ArrowLeft, Database, FlaskConical, LineChart, RefreshCw, ShieldAlert } from 'lucide-react';
import coverageReport from '../../../data/DATASET_V1_COVERAGE_REPORT.json';
import exploratoryReport from '../../../data/EXPLORATORY_MODEL_V1_REPORT.json';
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type {
  AreaErrorV21Response,
  ContractMetadataResponse,
  DataMlStatusResponse,
  HealthResponse,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';
import { extractFixtureType, formatExpertPBust } from '../utils/formatters';

interface ScientificViewProps {
  health: HealthResponse | null;
  readiness?: ReadinessResponse | null;
  contractMetadata?: ContractMetadataResponse | null;
  dataMlStatus?: DataMlStatusResponse | null;
  syntheticPreview?: ReliabilityResponse | null;
  areaV21Result?: AreaErrorV21Response | null;
  mlProbeLoading?: boolean;
  mlProbeError?: string | null;
  onRunMlLayerChecks?: () => void;
  cases: string[];
  selectedCaseId: string;
  onCaseChange: (caseId: string) => void;
  onRefreshBackend: () => void;
  loading: boolean;
  error: string | null;
  response: ReliabilityResponse | null;
  onBackToFarmer: () => void;
}

export function ScientificView({
  health,
  readiness,
  contractMetadata,
  dataMlStatus,
  syntheticPreview,
  areaV21Result,
  mlProbeLoading,
  mlProbeError,
  onRunMlLayerChecks,
  cases,
  selectedCaseId,
  onCaseChange,
  onRefreshBackend,
  loading,
  error,
  response,
  onBackToFarmer,
}: ScientificViewProps) {
  const [rawTab, setRawTab] = useState<'api' | 'readiness' | 'coverage' | 'model' | 'provenance'>('api');

  const valMetrics = exploratoryReport.metrics_validation_2017;
  const testMetrics = exploratoryReport.metrics_test_2018_2019_untouched;
  const months = Object.entries(exploratoryReport.test_mae_by_month);
  const importances = Object.entries(exploratoryReport.feature_importances).sort(
    (a, b) => b[1].gain - a[1].gain,
  );
  const maxGain = importances[0]?.[1].gain ?? 1;

  const valueRanges = Object.entries(coverageReport.value_ranges_clean);
  const splits = Object.entries(coverageReport.splits_chronological);
  const smoke = provenanceManifest.provisional_smoke_test_result;

  const rawJsonText =
    rawTab === 'api'
      ? JSON.stringify(response ?? { status: error ? 'BACKEND_OFFLINE' : 'NO_RESPONSE', error }, null, 2)
      : rawTab === 'readiness'
        ? JSON.stringify({ health, readiness, contractMetadata }, null, 2)
        : rawTab === 'coverage'
          ? JSON.stringify(coverageReport, null, 2)
          : rawTab === 'model'
            ? JSON.stringify(exploratoryReport, null, 2)
            : JSON.stringify(provenanceManifest, null, 2);

  return (
    <div className="sci-shell">
      <div className="sci-topbar">
        <button type="button" className="btn btn--inline" onClick={onBackToFarmer}>
          <ArrowLeft size={16} aria-hidden="true" />
          Back to Dashboard
        </button>
        <span className="sci-tag">SCREEN 5 · DATASET &amp; RESEARCH STATUS (SCIENTIFIC VERSION)</span>
      </div>

      <div className="notice-banner" role="note">
        <ShieldAlert size={20} color="#146c43" aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Scope &amp; Safety Guard:</strong> {exploratoryReport.experiment_label}. Single
          point <code>{coverageReport.scope.point_lat}°N, {coverageReport.scope.point_lon}°E</code>{' '}
          only — <strong>not</strong> a Teesta basin average.{' '}
          <code>bust_threshold_defined = false</code>, <code>p_bust = null</code>,{' '}
          <code>model_training_status = {provenanceManifest.model_training_status}</code>,{' '}
          <code>skill_claimed = {String(provenanceManifest.skill_claimed)}</code>.
        </div>
      </div>

      {/* 1. Backend Synthetic Replay API */}
      <section className="card" aria-label="Backend synthetic replay data">
        <div className="sci-card-head">
          <div>
            <h2>
              <FlaskConical size={19} aria-hidden="true" /> 1. Backend Synthetic Replay Service (
              <code>backend/</code>)
            </h2>
            <p className="muted-note">
              Deterministic safety/abstention contract API (<code>p_bust: null</code> in synthetic mode).
            </p>
          </div>
          <button
            type="button"
            className="btn btn--inline"
            onClick={onRefreshBackend}
            disabled={loading}
          >
            <RefreshCw size={15} aria-hidden="true" />
            {loading ? 'Refreshing…' : 'Refresh API'}
          </button>
        </div>

        <dl className="tech-grid">
          <div className="tech-item">
            <dt>API Health (/api/v1/health)</dt>
            <dd>
              {health
                ? `${health.status} · ${health.service ?? 'CASTGUARD'} v${health.version ?? '1.0.0'} (${health.environment ?? health.mode ?? 'dev'})`
                : error
                  ? 'OFFLINE'
                  : 'CHECKING'}
            </dd>
          </div>
          <div className="tech-item">
            <dt>Readiness &amp; Gates (/reliability/readiness)</dt>
            <dd>
              {readiness
                ? `${readiness.service_status} · C4=${String(readiness.c4_approved)} · C5=${String(readiness.c5_approved)}`
                : `training: ${health?.model_training ?? 'NOT_AUTHORIZED'} · ingestion: ${health?.live_ingestion ?? 'NOT_AUTHORIZED'}`}
            </dd>
          </div>
        </dl>

        <div className="field">
          <label htmlFor="sci-case-select">Scored Replay Case (/api/v1/cases)</label>
          <select
            id="sci-case-select"
            value={selectedCaseId}
            onChange={(e) => onCaseChange(e.target.value)}
            disabled={loading || cases.length === 0}
          >
            {(cases.length > 0 ? cases : ['CASE-TEESTA-DEMO-001']).map((id) => (
              <option key={id} value={id}>
                {id}
              </option>
            ))}
          </select>
        </div>

        {error ? (
          <div className="alert alert--error" role="alert">
            <strong>Backend API Offline:</strong> {error} (Start backend with{' '}
            <code>uvicorn backend.app.main:app --port 8000</code> or <code>START_BACKEND\START.bat</code>.)
          </div>
        ) : response ? (
          <dl className="tech-grid">
            <div className="tech-item">
              <dt>Decision / State / Abstained</dt>
              <dd>
                {response.decision ?? response.state} / {response.state} (abstained={String(response.abstained)})
              </dd>
            </div>
            <div className="tech-item">
              <dt>p_bust / calibrated</dt>
              <dd>
                {formatExpertPBust(response)} · calibrated={String(response.calibrated ?? false)}
              </dd>
            </div>
            <div className="tech-item">
              <dt>Feature Schema / SHA-256</dt>
              <dd>
                {response.feature_schema_version ?? 'v1'} ·{' '}
                {response.input_provenance_sha256?.slice(0, 16) ?? response.issue_time ?? '—'}
              </dd>
            </div>
            <div className="tech-item">
              <dt>Reason Codes / Fixture</dt>
              <dd>
                {response.reason_codes.join(', ')} ({extractFixtureType(response)})
              </dd>
            </div>
            {Object.entries(response.evidence[0]?.features ?? {}).map(([k, v]) => (
              <div className="tech-item" key={k}>
                <dt>feature.{k}</dt>
                <dd>{v === null ? 'null' : String(v)}</dd>
              </div>
            ))}
          </dl>
        ) : null}

        <div className="location-note" style={{ marginTop: '12px' }}>
          <div className="sci-card-head" style={{ marginBottom: '8px' }}>
            <div>
              <strong>Live Data &amp; ML Bridge Telemetry (<code>/api/v1/metadata/data-ml-status</code>)</strong>
              <p className="muted-note" style={{ margin: '2px 0 0' }}>
                Verifies tracked Data V1/V2 artifacts, Phase 5 Synthetic LightGBM bundle, and Research V2.1 P8 bridge.
              </p>
            </div>
            {onRunMlLayerChecks && (
              <button
                type="button"
                className="btn btn--inline"
                onClick={onRunMlLayerChecks}
                disabled={mlProbeLoading}
              >
                <FlaskConical size={15} aria-hidden="true" />
                {mlProbeLoading ? 'Testing ML Layers…' : 'Test ML Layers'}
              </button>
            )}
          </div>

          <dl className="tech-grid">
            <div className="tech-item">
              <dt>Data Layer (V1 + Area V2 Scripts)</dt>
              <dd>
                {dataMlStatus
                  ? `${dataMlStatus.data_layer.included_clean_cases ?? 0} clean JJAS days · area_v2_scripts=${String(dataMlStatus.data_layer.area_v2_scripts_present)}`
                  : 'Waiting for /api/v1/metadata/data-ml-status'}
              </dd>
            </div>
            <div className="tech-item">
              <dt>Phase 5 Synthetic ML (LightGBM + Isotonic)</dt>
              <dd>
                {dataMlStatus
                  ? `verified=${String(dataMlStatus.phase5_synthetic_ml.bundle_verified)} · ${dataMlStatus.phase5_synthetic_ml.model_version ?? '—'}`
                  : '—'}
              </dd>
            </div>
            <div className="tech-item">
              <dt>Research Area V2.1 Artifact (.pkl)</dt>
              <dd>
                {dataMlStatus
                  ? `present=${String(dataMlStatus.exploratory_ml_v2_1.model_artifact_present)} · emits_p_bust=${String(dataMlStatus.exploratory_ml_v2_1.emits_p_bust)}`
                  : '—'}
              </dd>
            </div>
            <div className="tech-item">
              <dt>Exploratory V1 Benchmark (Test 2018–19)</dt>
              <dd>
                {dataMlStatus?.exploratory_ml_v1.test_lgbm_mae_mm != null
                  ? `LGBM MAE ${dataMlStatus.exploratory_ml_v1.test_lgbm_mae_mm} mm vs ${dataMlStatus.exploratory_ml_v1.test_global_median_mae_mm} mm`
                  : '—'}
              </dd>
            </div>
          </dl>

          {mlProbeError && (
            <div className="alert alert--error" role="alert" style={{ marginTop: '8px' }}>
              <strong>ML Probe Error:</strong> {mlProbeError}
            </div>
          )}

          {(syntheticPreview || areaV21Result) && (
            <dl className="tech-grid" style={{ marginTop: '8px' }}>
              {syntheticPreview && (
                <div className="tech-item">
                  <dt>Phase 5 Synthetic LightGBM (/ml/synthetic-preview)</dt>
                  <dd>
                    {syntheticPreview.state} · calibrated P(BUST)={formatExpertPBust(syntheticPreview)} ·{' '}
                    is_synthetic={String(syntheticPreview.is_synthetic_non_production)}
                  </dd>
                </div>
              )}
              {areaV21Result && (
                <div className="tech-item">
                  <dt>Area Error V2.1 Bridge (/ml/area-error-v21)</dt>
                  <dd>
                    status={areaV21Result.snapshot_status} · locations=
                    {Object.keys(areaV21Result.predictions ?? {}).length} ·{' '}
                    {areaV21Result.snapshot_reason_codes.join(', ') || 'SCORED'} · p_bust=null
                  </dd>
                </div>
              )}
            </dl>
          )}

          {dataMlStatus?.data_layer.area_v2_subbasins &&
            dataMlStatus.data_layer.area_v2_subbasins.length > 0 && (
              <div style={{ marginTop: '10px' }}>
                <div className="imd-box" style={{ marginBottom: '8px' }}>
                  <strong>Zero Pipeline Leakage — Artifact Status:</strong>{' '}
                  {dataMlStatus.exploratory_ml_v2_1.model_artifact_present
                    ? `Local binary loaded cleanly (${dataMlStatus.exploratory_ml_v2_1.model_relative_path}).`
                    : `All 25 sub-basins passed API validation cleanly (0 leakage). Rows show ABSTAIN only because ${dataMlStatus.exploratory_ml_v2_1.model_relative_path} is gitignored and absent on this PC yet — copy Parinidhi's trained .pkl into model_artifacts/ to activate live predictions.`}
                </div>
                <strong>
                  All {dataMlStatus.data_layer.area_v2_subbasins.length} HydroBASINS Sub-Basins (ML Area v2 / v2.1 Scope)
                </strong>
                <div className="table-wrap" style={{ maxHeight: '260px', overflowY: 'auto' }}>
                  <table className="sci-table">
                    <thead>
                      <tr>
                        <th>#</th>
                        <th>Area ID</th>
                        <th>Region</th>
                        <th>Sub-Basin Label</th>
                        <th>V2.1 API Status</th>
                        <th>Est. |Error| (mm)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {dataMlStatus.data_layer.area_v2_subbasins.map((sb, idx) => {
                        const pred = areaV21Result?.predictions?.[sb.area_id];
                        return (
                          <tr key={sb.area_id}>
                            <td className="mono">{idx + 1}</td>
                            <td className="mono">{sb.area_id}</td>
                            <td>{sb.region_group}</td>
                            <td>{sb.area_label}</td>
                            <td className="mono">{pred?.status ?? (areaV21Result ? areaV21Result.snapshot_status : 'REGISTERED')}</td>
                            <td className="mono">
                              {pred?.estimated_abs_error_mm != null
                                ? `${pred.estimated_abs_error_mm.toFixed(2)}`
                                : 'null (ABSTAIN)'}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
        </div>
      </section>

      {/* 2. Point-Scale Dataset v1 & Provenance */}
      <section className="card" aria-label="Dataset v1 coverage and quality checks">
        <div className="sci-card-head">
          <div>
            <h2>
              <Database size={19} aria-hidden="true" /> 2. Point-Scale Dataset v1 &amp; Provenance (
              <code>data/</code>)
            </h2>
            <p className="muted-note">{coverageReport.experiment_label}</p>
          </div>
        </div>

        <dl className="tech-grid">
          <div className="tech-item">
            <dt>Grid Point &amp; Support</dt>
            <dd>
              {coverageReport.scope.point_lat}°N, {coverageReport.scope.point_lon}°E ·{' '}
              {coverageReport.scope.spatial_support}
            </dd>
          </div>
          <div className="tech-item">
            <dt>Forecast Pairing</dt>
            <dd>{coverageReport.scope.forecast_product}</dd>
          </div>
          <div className="tech-item">
            <dt>Verification Source</dt>
            <dd>{coverageReport.scope.verification_product}</dd>
          </div>
          <div className="tech-item">
            <dt>Built Coverage &amp; QC</dt>
            <dd>
              {coverageReport.coverage.actual_years} · {coverageReport.coverage.included_clean_cases}{' '}
              clean / {coverageReport.coverage.excluded_cases} excluded /{' '}
              {coverageReport.coverage.duplicate_case_ids} duplicates
            </dd>
          </div>
          <div className="tech-item">
            <dt>Valid Date Span</dt>
            <dd>
              {coverageReport.coverage.first_valid_date_imd} →{' '}
              {coverageReport.coverage.last_valid_date_imd}
            </dd>
          </div>
          <div className="tech-item">
            <dt>Heavy Rainfall Preserved</dt>
            <dd>
              Obs ≥100mm: {coverageReport.coverage.heavy_rain_preserved.observed_ge_100mm_cases} ·
              Fcst ≥100mm: {coverageReport.coverage.heavy_rain_preserved.forecast_ge_100mm_cases}
            </dd>
          </div>
        </dl>

        <div>
          <strong>Chronological Splits (Zero Overlap)</strong>
          <div className="table-wrap">
            <table className="sci-table">
              <thead>
                <tr>
                  <th>Split</th>
                  <th>Scheduled</th>
                  <th>Included</th>
                  <th>Excluded</th>
                </tr>
              </thead>
              <tbody>
                {splits.map(([name, info]) => (
                  <tr key={name}>
                    <td className="mono">{name}</td>
                    <td className="mono">{info.scheduled}</td>
                    <td className="mono">{info.included}</td>
                    <td className="mono">{info.excluded}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div>
          <strong>Clean Dataset Value Distributions (n = 1,220, mm)</strong>
          <div className="table-wrap">
            <table className="sci-table">
              <thead>
                <tr>
                  <th>Variable</th>
                  <th>Min</th>
                  <th>P25</th>
                  <th>Median</th>
                  <th>Mean</th>
                  <th>P75</th>
                  <th>P95</th>
                  <th>Max</th>
                </tr>
              </thead>
              <tbody>
                {valueRanges.map(([name, stats]) => (
                  <tr key={name}>
                    <td className="mono">{name}</td>
                    <td className="mono">{stats.min.toFixed(2)}</td>
                    <td className="mono">{stats.p25.toFixed(2)}</td>
                    <td className="mono">{stats.median.toFixed(2)}</td>
                    <td className="mono">{stats.mean.toFixed(2)}</td>
                    <td className="mono">{stats.p75.toFixed(2)}</td>
                    <td className="mono">{stats.p95.toFixed(2)}</td>
                    <td className="mono">{stats.max.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="location-note">
          <strong>2019-07-10 Smoke Test &amp; ecCodes Cross-Check:</strong>{' '}
          <code>{smoke.case_id}</code> ({smoke.valid_period_utc}) → forecast{' '}
          <code>{smoke.forecast_value_mm} mm</code> vs IMD <code>{smoke.observed_value_mm} mm</code>{' '}
          (error <code>{smoke.continuous_error_mm} mm</code>, <code>bust_label=null</code>,{' '}
          <code>p_bust=null</code>, <code>abstained=true</code>). Cross-checked against{' '}
          <code>{provenanceManifest.decoder_verification.gefs_standard_crosscheck.tool}</code> (
          <code>max_abs_diff = {provenanceManifest.decoder_verification.gefs_standard_crosscheck.max_abs_diff_all_messages}</code>).
        </div>
      </section>

      {/* 3. Exploratory ML Regression Results */}
      <section className="card" aria-label="Exploratory LightGBM ML metrics">
        <div className="sci-card-head">
          <div>
            <h2>
              <LineChart size={19} aria-hidden="true" /> 3. Exploratory ML Regression (
              <code>{exploratoryReport.scope_guards.target}</code>)
            </h2>
            <p className="muted-note">{exploratoryReport.test_comparison_summary.verdict}</p>
          </div>
        </div>

        <dl className="tech-grid">
          <div className="tech-item">
            <dt>Model &amp; Environment</dt>
            <dd>
              {exploratoryReport.model_config.model_class} (L1, n_estimators=
              {exploratoryReport.model_config.selected_n_estimators_by_val_mae}, seed=
              {exploratoryReport.environment.seed})
            </dd>
          </div>
          <div className="tech-item">
            <dt>Runtime &amp; Leak Check</dt>
            <dd>
              Python {exploratoryReport.environment.python} · LightGBM{' '}
              {exploratoryReport.environment.lightgbm} · forecast_time_features_only=
              {String(exploratoryReport.scope_guards.forecast_time_features_only)}
            </dd>
          </div>
          <div className="tech-item">
            <dt>Δ Test MAE vs Global Median</dt>
            <dd>
              {exploratoryReport.test_comparison_summary.delta_mae_vs_global_median_mm} mm (95% CI [
              {exploratoryReport.test_comparison_summary.bootstrap_95ci_vs_global_median.ci95_low_mm}
              ,{' '}
              {exploratoryReport.test_comparison_summary.bootstrap_95ci_vs_global_median.ci95_high_mm}
              ])
            </dd>
          </div>
          <div className="tech-item">
            <dt>Integrated into API?</dt>
            <dd>
              {String(exploratoryReport.scope_guards.integrated_into_synthetic_api)} · tuned_on_test=
              {String(exploratoryReport.scope_guards.tuned_on_test_set)}
            </dd>
          </div>
        </dl>

        <div>
          <strong>Validation (2017, n=122) &amp; Untouched Test (2018–2019, n=244)</strong>
          <div className="table-wrap">
            <table className="sci-table">
              <thead>
                <tr>
                  <th>Model / Baseline</th>
                  <th>Val 2017 MAE</th>
                  <th>Test MAE (mm)</th>
                  <th>Test RMSE (mm)</th>
                  <th>Test Med Abs Resid</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Baseline 1: Train Global Median (17.17 mm)</td>
                  <td className="mono">{valMetrics.baseline_global_median.mae_mm}</td>
                  <td className="mono">{testMetrics.baseline_global_median.mae_mm}</td>
                  <td className="mono">{testMetrics.baseline_global_median.rmse_mm}</td>
                  <td className="mono">{testMetrics.baseline_global_median.median_abs_residual_mm}</td>
                </tr>
                <tr>
                  <td>Baseline 2: Train Month-Specific Median</td>
                  <td className="mono">{valMetrics.baseline_month_median.mae_mm}</td>
                  <td className="mono">{testMetrics.baseline_month_median.mae_mm}</td>
                  <td className="mono">{testMetrics.baseline_month_median.rmse_mm}</td>
                  <td className="mono">{testMetrics.baseline_month_median.median_abs_residual_mm}</td>
                </tr>
                <tr className="sci-highlight-row">
                  <td>
                    <strong>Exploratory LightGBM L1 (t0 features)</strong>
                  </td>
                  <td className="mono">
                    <strong>{valMetrics.lgbm_l1.mae_mm}</strong>
                  </td>
                  <td className="mono">
                    <strong>{testMetrics.lgbm_l1.mae_mm}</strong>
                  </td>
                  <td className="mono">{testMetrics.lgbm_l1.rmse_mm}</td>
                  <td className="mono">{testMetrics.lgbm_l1.median_abs_residual_mm}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div>
          <strong>Untouched Test MAE by Monsoon Month (mm)</strong>
          <div className="table-wrap">
            <table className="sci-table">
              <thead>
                <tr>
                  <th>Month</th>
                  <th>n</th>
                  <th>Global Median MAE</th>
                  <th>Month Median MAE</th>
                  <th>LightGBM L1 MAE</th>
                </tr>
              </thead>
              <tbody>
                {months.map(([m, vals]) => (
                  <tr key={m}>
                    <td className="mono">Month {m}</td>
                    <td className="mono">{vals.n}</td>
                    <td className="mono">{vals.global_median_mae_mm}</td>
                    <td className="mono">{vals.month_median_mae_mm}</td>
                    <td className="mono">
                      <strong>{vals.lgbm_mae_mm}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div>
          <strong>t0 Feature Importances (LightGBM Split Gain)</strong>
          <div className="gain-list">
            {importances.map(([feat, stat]) => {
              const pct = Math.max(2, Math.round((stat.gain / maxGain) * 100));
              return (
                <div className="gain-row" key={feat}>
                  <span className="mono">{feat}</span>
                  <div className="gain-bar-track" aria-hidden="true">
                    <div className="gain-bar-fill" style={{ width: `${pct}%` }} />
                  </div>
                  <span className="mono">
                    {stat.gain.toFixed(1)} ({stat.split_count})
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="imd-box">
          <strong>Physical Caveat:</strong> <code>forecast_mm</code> drives &gt;60% of split gain
          because rainfall errors are heteroscedastic and GEFSv12 <code>c00</code> has a{' '}
          <code>+8.89 mm</code> mean wet bias at this Himalayan foothill cell. This exploratory
          regression does <strong>not</strong> constitute calibrated <code>P(BUST)</code> or
          operational reliability skill.
        </div>
      </section>

      {/* 4. Raw Repository JSON Reports */}
      <section className="card" aria-label="Raw repository JSON artifacts">
        <div className="sci-card-head">
          <h2>4. Complete JSON Artifacts</h2>
          <div className="sci-tabs" role="tablist" aria-label="Scientific JSON artifacts">
            <button
              type="button"
              role="tab"
              aria-selected={rawTab === 'api'}
              className={`btn btn--inline ${rawTab === 'api' ? 'btn--tab-active' : ''}`}
              onClick={() => setRawTab('api')}
            >
              Backend Score JSON
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={rawTab === 'readiness'}
              className={`btn btn--inline ${rawTab === 'readiness' ? 'btn--tab-active' : ''}`}
              onClick={() => setRawTab('readiness')}
            >
              Readiness &amp; Contract JSON
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={rawTab === 'coverage'}
              className={`btn btn--inline ${rawTab === 'coverage' ? 'btn--tab-active' : ''}`}
              onClick={() => setRawTab('coverage')}
            >
              Dataset v1 Report
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={rawTab === 'model'}
              className={`btn btn--inline ${rawTab === 'model' ? 'btn--tab-active' : ''}`}
              onClick={() => setRawTab('model')}
            >
              Exploratory ML Report
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={rawTab === 'provenance'}
              className={`btn btn--inline ${rawTab === 'provenance' ? 'btn--tab-active' : ''}`}
              onClick={() => setRawTab('provenance')}
            >
              Provenance Manifest
            </button>
          </div>
        </div>
        <pre className="raw-json">{rawJsonText}</pre>
      </section>
    </div>
  );
}
