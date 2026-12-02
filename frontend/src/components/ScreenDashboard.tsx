import { useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  Calendar,
  CheckCircle2,
  MapPin,
  MinusCircle,
  RefreshCw,
  SlidersHorizontal,
} from 'lucide-react';
import coverageReport from '../../../data/DATASET_V1_COVERAGE_REPORT.json';
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type { LanguageStrings } from '../i18n/translations';
import type {
  HealthResponse,
  ReliabilityResponse,
  UserAudienceMode,
} from '../types/reliability';
import {
  computeLeadHours,
  extractFixtureType,
  extractPrimaryFeatures,
  formatDualTimestamp,
  formatMissingMm,
  formatPointLabel,
  resolveReliabilityDecision,
} from '../utils/formatters';
import {
  BackendErrorAlert,
  EmptyCasesAlert,
  LoadingCard,
} from './StateFeedback';

export const VERIFIED_SMOKE_OPTION_ID = 'verified-smoke-2019-07-10';

interface ScreenDashboardProps {
  health: HealthResponse | null;
  cases: string[];
  selectedRecordId: string;
  onSelectRecord: (recordId: string) => void;
  onRefresh: () => void;
  loading: boolean;
  error: string | null;
  emptyCases: boolean;
  response: ReliabilityResponse | null;
  audienceMode: UserAudienceMode;
  t: LanguageStrings;
}

export function ScreenDashboard({
  health,
  cases,
  selectedRecordId,
  onSelectRecord,
  onRefresh,
  loading,
  error,
  emptyCases,
  response,
  audienceMode,
  t,
}: ScreenDashboardProps) {
  const [openGlossaryTerm, setOpenGlossaryTerm] = useState<string | null>(null);
  const [copiedJson, setCopiedJson] = useState(false);

  const isVerifiedSmoke = selectedRecordId === VERIFIED_SMOKE_OPTION_ID;
  const smoke = provenanceManifest.provisional_smoke_test_result;

  const caseOptions: Array<{ id: string; label: string }> = [
    ...cases.map((id) => ({
      id,
      label: `${id} (SYNTHETIC DEMO — backend API)`,
    })),
    {
      id: VERIFIED_SMOKE_OPTION_ID,
      label: `${smoke.case_id} (REAL VERIFIED RETROSPECTIVE — 2019-07-10)`,
    },
  ];

  const activeLeadText = isVerifiedSmoke
    ? '+3 to +27 h'
    : response
      ? `+${computeLeadHours(response.issue_time, response.valid_time) ?? 24} ${t.hoursAheadSuffix}`
      : '—';

  async function handleCopyRaw() {
    try {
      const payload = isVerifiedSmoke ? smoke : response;
      await navigator.clipboard.writeText(JSON.stringify(payload, null, 2));
      setCopiedJson(true);
      window.setTimeout(() => setCopiedJson(false), 2000);
    } catch {
      setCopiedJson(false);
    }
  }

  function renderForecastCard() {
    if (isVerifiedSmoke) {
      const issued = formatDualTimestamp(smoke.forecast_issue_time_utc);
      const [winStartRaw, winEndRaw] = smoke.valid_period_utc.split('/');
      const winStart = formatDualTimestamp(winStartRaw);
      const winEnd = formatDualTimestamp(winEndRaw);
      const badgeCopy = t.badges.ABSTAIN;

      return (
        <article className="card result-card--ABSTAIN" aria-label="Verified smoke forecast record">
          <div className="record-header-row">
            <h2>{t.recordTitle}</h2>
            <span className="record-kind-pill record-kind-pill--real">
              REAL VERIFIED RETROSPECTIVE SMOKE CHECK
            </span>
          </div>

          <div
            className="state-pill state-pill--ABSTAIN"
            role="status"
            aria-live="polite"
            data-testid="reliability-badge"
          >
            <MinusCircle size={20} aria-hidden="true" />
            <span>
              {badgeCopy.symbol} {badgeCopy.badgeLabel}
            </span>
            <span className="sr-only">{badgeCopy.srText}</span>
          </div>

          <p className="one-line-summary">{badgeCopy.oneLineSummary}</p>

          <div className="abstain-reason-box" data-testid="abstention-reason-box">
            <strong>{t.abstainReasonTitle}</strong> {t.decisionReasons.NO_VALIDATED_MODEL} (
            <code>bust_threshold_status = {provenanceManifest.bust_threshold_status}</code>,{' '}
            <code>p_bust = null</code>)
          </div>

          <dl className="record-grid">
            <div className="record-item">
              <dt>
                <MapPin size={14} aria-hidden="true" /> {t.locationLabel}
              </dt>
              <dd>
                <strong>{formatPointLabel(smoke.grid_cell.lat, smoke.grid_cell.lon)}</strong>
                <span className="sub-detail">{t.pointVsBasinNote}</span>
              </dd>
            </div>
            <div className="record-item">
              <dt>
                <Calendar size={14} aria-hidden="true" /> {t.issuedLabel}
              </dt>
              <dd>
                <span>{issued.utc}</span>
                <span className="sub-detail">{issued.ist}</span>
              </dd>
            </div>
            <div className="record-item">
              <dt>{t.validWindowLabel}</dt>
              <dd>
                <span>
                  {winStart.utc} → {winEnd.utc}
                </span>
                <span className="sub-detail">
                  {winStart.ist} → {winEnd.ist} (24h IMD ending 03:00 UTC / 08:30 IST)
                </span>
              </dd>
            </div>
            <div className="record-item">
              <dt>{t.leadTimeLabel}</dt>
              <dd>+3 to +27 h (GEFSv12 00Z accumulation)</dd>
            </div>
            <div className="record-item">
              <dt>{t.forecastValueLabel}</dt>
              <dd>{formatMissingMm(smoke.forecast_value_mm, t.missingValueText)}</dd>
            </div>
            <div className="record-item">
              <dt>{t.sourceVersionLabel}</dt>
              <dd>
                NOAA GEFSv12 c00 (APCP/tp, GRIB2 manifest v{provenanceManifest.manifest_version})
              </dd>
            </div>
            <div className="record-item">
              <dt>{t.observedValueLabel}</dt>
              <dd>
                {formatMissingMm(smoke.observed_value_mm, t.missingValueText)}
                <span className="sub-detail">IMD 0.25° gridded (ind2019_rfp25.nc)</span>
              </dd>
            </div>
            <div className="record-item">
              <dt>{t.signedErrorLabel}</dt>
              <dd>{formatMissingMm(smoke.continuous_error_mm, t.missingValueText)}</dd>
            </div>
            <div className="record-item">
              <dt>{t.pBustLabel}</dt>
              <dd>— (ABSTAIN · bust threshold unset)</dd>
            </div>
            <div className="record-item">
              <dt>{t.datasetModelVersionLabel}</dt>
              <dd>
                dataset_v1 ({coverageReport.coverage.actual_years}) · model_training_status:{' '}
                {provenanceManifest.model_training_status}
              </dd>
            </div>
          </dl>

          <div className="next-step-box">{badgeCopy.guidance}</div>
        </article>
      );
    }

    if (loading) {
      return <LoadingCard text={t.loadingText} />;
    }
    if (error) {
      return <BackendErrorAlert message={error} onRetry={onRefresh} t={t} />;
    }
    if (emptyCases) {
      return <EmptyCasesAlert onRetry={onRefresh} t={t} />;
    }
    if (!response) {
      return null;
    }

    const decision = resolveReliabilityDecision(response, health);
    const badgeCopy = t.badges[decision.effectiveState];
    const issued = formatDualTimestamp(response.issue_time);
    const valid = formatDualTimestamp(response.valid_time);
    const leadHours = computeLeadHours(response.issue_time, response.valid_time);
    const primaryFeatures = extractPrimaryFeatures(response);
    const prov = response.provenance[0];

    const BadgeIcon =
      decision.effectiveState === 'TRUST'
        ? CheckCircle2
        : decision.effectiveState === 'CAUTION'
          ? AlertTriangle
          : MinusCircle;

    const abstainReasonText = t.decisionReasons[decision.reasonKey];

    return (
      <article
        className={`card result-card--${decision.effectiveState}`}
        aria-label="Forecast reliability dashboard card"
      >
        <div className="record-header-row">
          <h2>{t.recordTitle}</h2>
          <span className="record-kind-pill record-kind-pill--synthetic">
            {decision.isSynthetic ? 'SYNTHETIC REPLAY RECORD' : 'LIVE API RECORD'}
          </span>
        </div>

        <div
          className={`state-pill state-pill--${decision.effectiveState}`}
          role="status"
          aria-live="polite"
          data-testid="reliability-badge"
        >
          <BadgeIcon size={20} aria-hidden="true" />
          <span>
            {badgeCopy.symbol} {badgeCopy.badgeLabel}
          </span>
          <span className="sr-only">{badgeCopy.srText}</span>
        </div>

        <p className="one-line-summary" data-testid="badge-one-line-summary">
          {badgeCopy.oneLineSummary}
        </p>

        {decision.effectiveState === 'ABSTAIN' && (
          <div className="abstain-reason-box" data-testid="abstention-reason-box">
            <strong>{t.abstainReasonTitle}</strong> {abstainReasonText}
          </div>
        )}

        <dl className="record-grid">
          <div className="record-item">
            <dt>
              <MapPin size={14} aria-hidden="true" /> {t.locationLabel}
            </dt>
            <dd>
              <strong>point: 26.5°N, 88.75°E</strong>
              <span className="sub-detail">
                ({formatPointLabel(response.location.lat, response.location.lon)} in fixture) ·{' '}
                {t.pointVsBasinNote}
              </span>
            </dd>
          </div>
          <div className="record-item">
            <dt>
              <Calendar size={14} aria-hidden="true" /> {t.issuedLabel}
            </dt>
            <dd>
              <span>{issued.utc}</span>
              <span className="sub-detail">{issued.ist}</span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.validWindowLabel}</dt>
            <dd>
              <span>
                {issued.utc} → {valid.utc}
              </span>
              <span className="sub-detail">
                {issued.ist} → {valid.ist}
              </span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.leadTimeLabel}</dt>
            <dd>
              {leadHours !== null ? `+${leadHours} ${t.hoursAheadSuffix}` : t.missingValueText}
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.forecastValueLabel}</dt>
            <dd>
              {t.missingValueText}
              <span className="sub-detail">
                /score endpoint returns variable &quot;{response.variable}&quot; only without numeric mm
              </span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.sourceVersionLabel}</dt>
            <dd>
              {prov?.source ?? 'synthetic_fixture'} · {extractFixtureType(response)} (schema v1.0)
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.observedValueLabel}</dt>
            <dd>
              {t.missingValueText}
              <span className="sub-detail">{t.pastOnlyNote}</span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.pBustLabel}</dt>
            <dd data-testid="p-bust-display">{decision.pBustDisplay}</dd>
          </div>
          <div className="record-item">
            <dt>{t.datasetModelVersionLabel}</dt>
            <dd>
              {prov?.model ?? 'deterministic_safety_demo'} ({prov?.model_status ?? 'NOT_A_TRAINED_MODEL'})
            </dd>
          </div>
        </dl>

        <div className="next-step-box">{badgeCopy.guidance}</div>

        {(audienceMode === 'hydrologist' || decision.wasOverriddenToAbstain) && (
          <details
            className="expert-disclosure"
            open={audienceMode === 'hydrologist'}
            data-testid="hydrologist-audit-panel"
          >
            <summary>{t.hydrologistPanelTitle}</summary>
            <div className="expert-body">
              <div className="location-note">
                <strong>{t.rawBackendNoteLabel}:</strong> Raw backend synthetic payload returned{' '}
                <code>state={decision.rawBackendState}</code> (
                <code>abstained={String(response.abstained)}</code>, <code>p_bust=null</code>). Per
                §3 Decision Table, UI resolves this to <code>ABSTAIN</code> until a calibrated
                non-synthetic model validates the signal.
              </div>
              <dl className="tech-grid">
                <div className="tech-item">
                  <dt>prediction_id</dt>
                  <dd>{response.prediction_id}</dd>
                </div>
                <div className="tech-item">
                  <dt>reason_codes</dt>
                  <dd>{response.reason_codes.join(', ') || 'NONE'}</dd>
                </div>
                {Object.entries(primaryFeatures).map(([k, v]) => (
                  <div className="tech-item" key={k}>
                    <dt>feature.{k}</dt>
                    <dd>{v === null ? 'null' : String(v)}</dd>
                  </div>
                ))}
              </dl>
              <div>
                <button type="button" className="btn btn--inline" onClick={handleCopyRaw}>
                  {copiedJson ? 'Copied JSON' : 'Copy JSON payload'}
                </button>
              </div>
              <pre className="raw-json">{JSON.stringify(response, null, 2)}</pre>
            </div>
          </details>
        )}
      </article>
    );
  }

  return (
    <div className="workspace-grid">
      <aside className="workspace-sidebar">
        <section className="card" aria-label="Select forecast record to inspect">
          <div className="panel-header">
            <span className="panel-title">
              <SlidersHorizontal size={16} aria-hidden="true" /> Inspection Parameters
            </span>
            <span className="panel-badge">POINT 0.25°</span>
          </div>

          <div className="controls-grid">
            <div className="field">
              <label htmlFor="record-select">{t.caseLabel}</label>
              <select
                id="record-select"
                value={selectedRecordId}
                onChange={(e) => onSelectRecord(e.target.value)}
                disabled={loading && !isVerifiedSmoke}
              >
                {caseOptions.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              className="btn btn--primary"
              onClick={onRefresh}
              disabled={loading && !isVerifiedSmoke}
            >
              <RefreshCw size={17} aria-hidden="true" />
              {loading && !isVerifiedSmoke ? t.checkingButton : t.checkButton}
            </button>
          </div>

          <div className="location-note">
            <strong>Support:</strong> <code>point: 26.5°N, 88.75°E</code> · {t.pointVsBasinNote}
          </div>
        </section>

        <section className="card" aria-label={t.glossaryTitle}>
          <div className="panel-header">
            <span className="panel-title">
              <BookOpen size={16} aria-hidden="true" /> {t.glossaryTitle}
            </span>
          </div>
          <div className="glossary-grid">
            {t.glossary.map((item) => {
              const isOpen = openGlossaryTerm === item.term;
              return (
                <div className="glossary-item" key={item.term}>
                  <button
                    type="button"
                    className="glossary-trigger"
                    aria-expanded={isOpen}
                    onClick={() => setOpenGlossaryTerm(isOpen ? null : item.term)}
                  >
                    <span>{item.term}</span>
                    <span>{isOpen ? '−' : '+'}</span>
                  </button>
                  <p className="glossary-plain">{item.plain}</p>
                  {isOpen && (
                    <p className="glossary-tech">
                      <strong>Technical definition:</strong> {item.technical}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      </aside>

      <div className="workspace-main">
        <div className="summary-banner" aria-label="Operational telemetry banner">
          <div className="summary-metric">
            <span className="summary-metric-label">Grid Point (Not Basin)</span>
            <span className="summary-metric-value">26.5°N, 88.75°E</span>
          </div>
          <div className="summary-metric">
            <span className="summary-metric-label">Lead Time</span>
            <span className="summary-metric-value">{activeLeadText}</span>
          </div>
          <div className="summary-metric">
            <span className="summary-metric-label">Calibrated P(BUST)</span>
            <span className="summary-metric-value">— (ABSTAIN)</span>
          </div>
          <div className="summary-metric">
            <span className="summary-metric-label">Record Mode</span>
            <span className="summary-metric-value">
              {isVerifiedSmoke ? 'REAL SMOKE' : 'SYNTHETIC DEMO'}
            </span>
          </div>
        </div>

        {renderForecastCard()}
      </div>
    </div>
  );
}
