import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  CloudRain,
  MapPin,
  MinusCircle,
  RefreshCw,
  ShieldCheck,
  Sprout,
} from 'lucide-react';
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type { LanguageStrings } from '../i18n/translations';
import type {
  HealthResponse,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';
import { formatSimpleIstTime, resolveReliabilityDecision } from '../utils/formatters';
import { CUSTOM_GEFS_OPTION_ID, VERIFIED_SMOKE_OPTION_ID } from './ScreenDashboard';
import {
  BackendErrorAlert,
  EmptyCasesAlert,
  LoadingCard,
} from './StateFeedback';

interface ScreenKishanProps {
  health: HealthResponse | null;
  readiness?: ReadinessResponse | null;
  cases: string[];
  selectedRecordId: string;
  onSelectRecord: (recordId: string) => void;
  onRefresh: () => void;
  loading: boolean;
  error: string | null;
  emptyCases: boolean;
  response: ReliabilityResponse | null;
  onExitKishanMode: () => void;
  t: LanguageStrings;
}

export function ScreenKishan({
  health,
  readiness,
  cases,
  selectedRecordId,
  onSelectRecord,
  onRefresh,
  loading,
  error,
  emptyCases,
  response,
  onExitKishanMode,
  t,
}: ScreenKishanProps) {
  const k = t.kishan;
  const isVerifiedSmoke = selectedRecordId === VERIFIED_SMOKE_OPTION_ID;
  const smoke = provenanceManifest.provisional_smoke_test_result;
  const activeSelection =
    selectedRecordId === CUSTOM_GEFS_OPTION_ID
      ? cases[0] || 'CASE-TEESTA-DEMO-001'
      : selectedRecordId;

  const caseOptions: Array<{ id: string; label: string }> = [
    ...(cases.length > 0 ? cases : ['CASE-TEESTA-DEMO-001']).map((id, idx) => ({
      id,
      label: `${k.demoOptionSuffix} ${idx + 1} (${id})`,
    })),
    {
      id: VERIFIED_SMOKE_OPTION_ID,
      label: k.pastExampleLabel,
    },
  ];

  function renderMainCard() {
    if (!isVerifiedSmoke && loading) {
      return <LoadingCard text={t.loadingText} />;
    }
    if (!isVerifiedSmoke && error) {
      return <BackendErrorAlert message={error} onRetry={onRefresh} t={t} />;
    }
    if (!isVerifiedSmoke && emptyCases) {
      return <EmptyCasesAlert onRetry={onRefresh} t={t} />;
    }

    const effectiveState = isVerifiedSmoke
      ? 'ABSTAIN'
      : response
        ? resolveReliabilityDecision(response, health, readiness).effectiveState
        : 'ABSTAIN';

    const copy = k.badges[effectiveState];
    const BadgeIcon =
      effectiveState === 'TRUST'
        ? CheckCircle2
        : effectiveState === 'CAUTION'
          ? AlertTriangle
          : MinusCircle;

    const [smokeStart, smokeEnd] = smoke.valid_period_utc.split('/');
    const whenDisplay = isVerifiedSmoke
      ? `${formatSimpleIstTime(smokeStart)} → ${formatSimpleIstTime(smokeEnd)}`
      : response?.issue_time && response?.valid_time
        ? `${formatSimpleIstTime(response.issue_time)} → ${formatSimpleIstTime(response.valid_time)}`
        : `${formatSimpleIstTime('2019-07-10T03:00:00Z')} → ${formatSimpleIstTime('2019-07-11T03:00:00Z')}`;

    return (
      <article
        className={`card kishan-card result-card--${effectiveState}`}
        aria-label="Kishan simple forecast trust card"
      >
        <p className="kishan-question">{k.question}</p>

        <div
          className={`state-pill state-pill--${effectiveState} kishan-badge`}
          role="status"
          aria-live="polite"
          data-testid="kishan-reliability-badge"
        >
          <BadgeIcon size={24} aria-hidden="true" />
          <span>{copy.label}</span>
          <span className="sr-only">{t.badges[effectiveState].srText}</span>
        </div>

        <p className="kishan-summary">{copy.summary}</p>

        <div className="kishan-advice-box" data-testid="kishan-advice-box">
          <strong>{copy.advice}</strong>
        </div>

        <div className="abstain-reason-box">
          <strong>{k.whyLabel}</strong> {isVerifiedSmoke ? k.whyPastExample : k.whySynthetic}
        </div>

        <dl className="kishan-info-grid">
          <div className="record-item">
            <dt>
              <MapPin size={15} aria-hidden="true" /> {k.whereLabel}
            </dt>
            <dd>{k.whereValue}</dd>
          </div>
          <div className="record-item">
            <dt>
              <Calendar size={15} aria-hidden="true" /> {k.whenLabel}
            </dt>
            <dd>{whenDisplay}</dd>
          </div>
          <div className="record-item">
            <dt>
              <CloudRain size={15} aria-hidden="true" /> {k.rainLabel}
            </dt>
            <dd>
              {isVerifiedSmoke ? (
                <span>
                  {k.rainPastPrefix} <strong>{smoke.forecast_value_mm.toFixed(1)} {k.rainPastUnit}</strong>{' '}
                  {k.rainPastVs} <strong>{smoke.observed_value_mm.toFixed(1)} {k.rainPastUnit}</strong>
                </span>
              ) : (
                <span>{k.rainMissing}</span>
              )}
            </dd>
          </div>
        </dl>

        <div className="imd-box kishan-safety-box">
          <ShieldCheck size={20} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong>{k.safetyTitle}</strong> {k.safetyBody}{' '}
            <a href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer">
              IMD Mausam
            </a>
          </div>
        </div>
      </article>
    );
  }

  return (
    <div className="kishan-shell" data-testid="kishan-mode-shell">
      <section className="card kishan-hero-card" aria-label="Kishan mode intro and check selector">
        <div className="kishan-hero-head">
          <span className="kishan-hero-icon" aria-hidden="true">
            <Sprout size={24} />
          </span>
          <div>
            <h2>{k.title}</h2>
            <p className="muted-note">{k.subtitle}</p>
          </div>
        </div>

        <div className="kishan-controls">
          <div className="field">
            <label htmlFor="kishan-record-select">{k.selectLabel}</label>
            <select
              id="kishan-record-select"
              value={activeSelection}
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
            className="btn btn--primary kishan-btn"
            onClick={onRefresh}
            disabled={loading && !isVerifiedSmoke}
          >
            <RefreshCw size={20} aria-hidden="true" />
            {loading && !isVerifiedSmoke ? t.checkingButton : k.checkButton}
          </button>
        </div>
      </section>

      {renderMainCard()}

      <div className="kishan-switch-footer">
        <span className="muted-note">{k.switchBackHint}</span>
        <button type="button" className="btn btn--inline" onClick={onExitKishanMode}>
          {k.exitButton}
        </button>
      </div>
    </div>
  );
}
