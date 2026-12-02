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
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type { LanguageStrings } from '../i18n/translations';
import type { HealthResponse, ReliabilityResponse } from '../types/reliability';
import {
  computeLeadHours,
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
  t,
}: ScreenDashboardProps) {
  const [openGlossaryTerm, setOpenGlossaryTerm] = useState<string | null>(null);

  const isVerifiedSmoke = selectedRecordId === VERIFIED_SMOKE_OPTION_ID;
  const smoke = provenanceManifest.provisional_smoke_test_result;

  const caseOptions: Array<{ id: string; label: string }> = [
    ...cases.map((id) => ({
      id,
      label: `${id} (Synthetic Demo Sample)`,
    })),
    {
      id: VERIFIED_SMOKE_OPTION_ID,
      label: `2019-07-10 Real Verified Point Check (42.39 vs 43.46 mm)`,
    },
  ];

  const activeLeadText = isVerifiedSmoke
    ? '+3 to +27 h'
    : response
      ? `+${computeLeadHours(response.issue_time, response.valid_time) ?? 24} ${t.hoursAheadSuffix}`
      : '—';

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
            <div>
              <p className="muted-note" style={{ fontWeight: 600 }}>
                {t.dashboardQuestion}
              </p>
              <h2>{t.recordTitle}</h2>
            </div>
            <span className="record-kind-pill record-kind-pill--real">
              REAL VERIFIED HISTORICAL CHECK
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
            <strong>{t.abstainReasonTitle}</strong> {t.decisionReasons.NO_VALIDATED_MODEL}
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
                <Calendar size={14} aria-hidden="true" /> {t.validWindowLabel}
              </dt>
              <dd>
                <span>
                  {winStart.ist} → {winEnd.ist}
                </span>
                <span className="sub-detail">
                  UTC: {winStart.utc} → {winEnd.utc} (Issued: {issued.utc} / {issued.ist})
                </span>
              </dd>
            </div>
            <div className="record-item">
              <dt>{t.forecastValueLabel}</dt>
              <dd>
                <span>{formatMissingMm(smoke.forecast_value_mm, t.missingValueText)}</span>
                <span className="sub-detail">NOAA GEFSv12 c00 (+3 to +27 h)</span>
              </dd>
            </div>
            <div className="record-item">
              <dt>{t.observedValueLabel}</dt>
              <dd>
                <span>
                  {formatMissingMm(smoke.observed_value_mm, t.missingValueText)} · Error:{' '}
                  {formatMissingMm(smoke.continuous_error_mm, t.missingValueText)}
                </span>
                <span className="sub-detail">IMD 0.25° daily gridded rain (ends 08:30 IST)</span>
              </dd>
            </div>
          </dl>

          <div className="next-step-box">{badgeCopy.guidance}</div>

          <p className="muted-note">
            Technical hashes, QC counts, and raw data live in the <strong>Provenance</strong> and{' '}
            <strong>Dataset Status</strong> tabs above.
          </p>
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
          <div>
            <p className="muted-note" style={{ fontWeight: 600 }}>
              {t.dashboardQuestion}
            </p>
            <h2>{t.recordTitle}</h2>
          </div>
          <span className="record-kind-pill record-kind-pill--synthetic">
            {decision.isSynthetic ? 'SYNTHETIC DEMO CHECK' : 'LIVE API CHECK'}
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
              <span className="sub-detail">{t.pointVsBasinNote}</span>
            </dd>
          </div>
          <div className="record-item">
            <dt>
              <Calendar size={14} aria-hidden="true" /> {t.validWindowLabel}
            </dt>
            <dd>
              <span>
                {issued.ist} → {valid.ist}
              </span>
              <span className="sub-detail">
                UTC: {issued.utc} → {valid.utc} ({leadHours !== null ? `+${leadHours} ${t.hoursAheadSuffix}` : '—'})
              </span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.forecastValueLabel}</dt>
            <dd>
              <span>{t.missingValueText}</span>
              <span className="sub-detail">Synthetic sample does not include real rain mm</span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.observedValueLabel}</dt>
            <dd>
              <span>{t.missingValueText}</span>
              <span className="sub-detail">{t.pastOnlyNote}</span>
            </dd>
          </div>
        </dl>

        <div className="next-step-box">{badgeCopy.guidance}</div>

        <p className="muted-note">
          Calibrated P(BUST): <strong data-testid="p-bust-display">{decision.pBustDisplay}</strong> ·
          Full technical provenance and SHA-256 hashes are in <strong>Provenance</strong> and{' '}
          <strong>Dataset Status</strong>.
        </p>
      </article>
    );
  }

  return (
    <div className="workspace-grid">
      <aside className="workspace-sidebar">
        <section className="card" aria-label="Select forecast record to inspect">
          <div className="panel-header">
            <span className="panel-title">
              <SlidersHorizontal size={16} aria-hidden="true" /> Quick Check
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
            <strong>Area covered:</strong> <code>point: 26.5°N, 88.75°E</code> · {t.pointVsBasinNote}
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
                      <strong>Detail:</strong> {item.technical}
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
