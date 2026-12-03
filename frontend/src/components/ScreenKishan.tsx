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
  AreaErrorV21Response,
  DataMlStatusResponse,
  HealthResponse,
  InlineForecastInput,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';
import {
  buildWindowFromLeadDay,
  formatSimpleIstTime,
  resolveReliabilityDecision,
} from '../utils/formatters';
import {
  AREA_BASIN_OPTION_PREFIX,
  CUSTOM_GEFS_OPTION_ID,
  DEFAULT_25_SUBBASINS,
  VERIFIED_SMOKE_OPTION_ID,
} from './ScreenDashboard';
import {
  BackendErrorAlert,
  EmptyCasesAlert,
  LoadingCard,
} from './StateFeedback';

interface ScreenKishanProps {
  health: HealthResponse | null;
  readiness?: ReadinessResponse | null;
  dataMlStatus?: DataMlStatusResponse | null;
  areaV21Result?: AreaErrorV21Response | null;
  cases: string[];
  selectedRecordId: string;
  onSelectRecord: (recordId: string) => void;
  inlineInput?: InlineForecastInput;
  onInlineInputChange?: (next: InlineForecastInput) => void;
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
  dataMlStatus,
  areaV21Result,
  cases,
  selectedRecordId,
  onSelectRecord,
  inlineInput,
  onInlineInputChange,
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
  const isCustomInline = selectedRecordId === CUSTOM_GEFS_OPTION_ID;
  const isAreaBasin = selectedRecordId.startsWith(AREA_BASIN_OPTION_PREFIX);
  const selectedBasinId = isAreaBasin
    ? selectedRecordId.slice(AREA_BASIN_OPTION_PREFIX.length)
    : null;
  const areaSubbasins =
    dataMlStatus?.data_layer.area_v2_subbasins &&
    dataMlStatus.data_layer.area_v2_subbasins.length > 0
      ? dataMlStatus.data_layer.area_v2_subbasins
      : DEFAULT_25_SUBBASINS;
  const selectedBasinMeta = selectedBasinId
    ? areaSubbasins.find((sb) => sb.area_id === selectedBasinId) ?? null
    : null;
  const smoke = provenanceManifest.provisional_smoke_test_result;

  const caseOptions: Array<{ id: string; label: string }> = [
    ...(cases.length > 0 ? cases : ['CASE-TEESTA-DEMO-001']).map((id, idx) => ({
      id,
      label: `${k.demoOptionSuffix} ${idx + 1} (${id})`,
    })),
    {
      id: CUSTOM_GEFS_OPTION_ID,
      label: k.customCheckLabel,
    },
    {
      id: VERIFIED_SMOKE_OPTION_ID,
      label: k.pastExampleLabel,
    },
  ];

  function updateMember(memberKey: keyof InlineForecastInput['member_precip_mm'], raw: string) {
    if (!inlineInput || !onInlineInputChange) return;
    const val = Number.parseFloat(raw);
    onInlineInputChange({
      ...inlineInput,
      member_precip_mm: {
        ...inlineInput.member_precip_mm,
        [memberKey]: Number.isFinite(val) && val >= 0 ? val : 0,
      },
    });
  }

  function renderMainCard() {
    if (!isVerifiedSmoke && loading) {
      return <LoadingCard text={t.loadingText} />;
    }
    if (!isVerifiedSmoke && error) {
      return <BackendErrorAlert message={error} onRetry={onRefresh} t={t} />;
    }
    if (!isVerifiedSmoke && !isCustomInline && !isAreaBasin && emptyCases) {
      return <EmptyCasesAlert onRetry={onRefresh} t={t} />;
    }

    if (isAreaBasin && selectedBasinMeta) {
      const basinPred = areaV21Result?.predictions?.[selectedBasinMeta.area_id];
      const isAreaOk =
        basinPred?.status === 'OK' && basinPred.estimated_abs_error_mm != null;
      const pillClass = isAreaOk ? 'state-pill--CAUTION' : 'state-pill--ABSTAIN';
      const cardClass = isAreaOk ? 'result-card--CAUTION' : 'result-card--ABSTAIN';
      const BadgeIcon = isAreaOk ? AlertTriangle : MinusCircle;
      const errMm = basinPred?.estimated_abs_error_mm;
      const cqr80 = basinPred?.conformal_80_interval_mm;
      const cqr90 = basinPred?.conformal_90_interval_mm;

      return (
        <article
          className={`card kishan-card ${cardClass}`}
          aria-label="Kishan sub-basin rain forecast guide"
        >
          <p className="kishan-question">{k.question}</p>

          <div
            className={`state-pill ${pillClass} kishan-badge`}
            role="status"
            aria-live="polite"
            data-testid="kishan-reliability-badge"
          >
            <BadgeIcon size={24} aria-hidden="true" />
            <span>
              {isAreaOk && errMm != null
                ? `${k.areaBadgeOk} (±${errMm.toFixed(1)} ${k.rainPastUnit})`
                : k.badges.ABSTAIN.label}
            </span>
          </div>

          <p className="kishan-summary">
            {isAreaOk ? k.areaSummaryOk : k.badges.ABSTAIN.summary}
          </p>

          <div className="kishan-advice-box" data-testid="kishan-advice-box">
            <strong>{isAreaOk ? k.areaAdviceOk : k.badges.ABSTAIN.advice}</strong>
          </div>

          <div className="abstain-reason-box">
            <strong>{k.whyLabel}</strong> {isAreaOk ? k.whyAreaOk : k.whyAreaAbstain}
          </div>

          <dl className="kishan-info-grid">
            <div className="record-item">
              <dt>
                <MapPin size={15} aria-hidden="true" /> {k.whereLabel}
              </dt>
              <dd>
                {selectedBasinMeta.area_label} ({selectedBasinMeta.region_group} · ID:{' '}
                {selectedBasinMeta.area_id})
              </dd>
            </div>
            <div className="record-item">
              <dt>
                <Calendar size={15} aria-hidden="true" /> {k.whenLabel}
              </dt>
              <dd>+3h → +27h (Day 1)</dd>
            </div>
            <div className="record-item">
              <dt>
                <CloudRain size={15} aria-hidden="true" /> {k.rainLabel}
              </dt>
              <dd>
                {isAreaOk && errMm != null ? (
                  <span>
                    ±{errMm.toFixed(2)} {k.rainPastUnit}
                    {cqr80
                      ? ` · 80%: ${cqr80[0].toFixed(1)}–${cqr80[1].toFixed(1)} ${k.rainPastUnit}`
                      : ''}
                    {cqr90
                      ? ` · 90%: ${cqr90[0].toFixed(1)}–${cqr90[1].toFixed(1)} ${k.rainPastUnit}`
                      : ''}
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
    const inlineWindow =
      isCustomInline && inlineInput
        ? buildWindowFromLeadDay(inlineInput.issue_time_utc, inlineInput.lead_day)
        : null;
    const whenDisplay = isVerifiedSmoke
      ? `${formatSimpleIstTime(smokeStart)} → ${formatSimpleIstTime(smokeEnd)}`
      : inlineWindow
        ? `${formatSimpleIstTime(inlineWindow.startUtc)} → ${formatSimpleIstTime(inlineWindow.endUtc)}`
        : response?.issue_time && response?.valid_time
          ? `${formatSimpleIstTime(response.issue_time)} → ${formatSimpleIstTime(response.valid_time)}`
          : `${formatSimpleIstTime('2019-07-10T03:00:00Z')} → ${formatSimpleIstTime('2019-07-11T03:00:00Z')}`;

    const customMemberValues = inlineInput ? Object.values(inlineInput.member_precip_mm) : [];
    const customMeanMm =
      customMemberValues.length > 0
        ? customMemberValues.reduce((sum, v) => sum + v, 0) / customMemberValues.length
        : null;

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
          <strong>{k.whyLabel}</strong>{' '}
          {isVerifiedSmoke ? k.whyPastExample : isCustomInline ? k.whyCustom : k.whySynthetic}
        </div>

        <dl className="kishan-info-grid">
          <div className="record-item">
            <dt>
              <MapPin size={15} aria-hidden="true" /> {k.whereLabel}
            </dt>
            <dd>
              {isCustomInline && inlineInput
                ? `${inlineInput.lat}°N, ${inlineInput.lon}°E`
                : k.whereValue}
            </dd>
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
                  {k.rainPastPrefix}{' '}
                  <strong>
                    {smoke.forecast_value_mm.toFixed(1)} {k.rainPastUnit}
                  </strong>{' '}
                  {k.rainPastVs}{' '}
                  <strong>
                    {smoke.observed_value_mm.toFixed(1)} {k.rainPastUnit}
                  </strong>
                </span>
              ) : isCustomInline && customMeanMm != null ? (
                <span>
                  {k.rainPastPrefix}{' '}
                  <strong>
                    {customMeanMm.toFixed(1)} {k.rainPastUnit}
                  </strong>{' '}
                  ({Math.min(...customMemberValues).toFixed(1)}–
                  {Math.max(...customMemberValues).toFixed(1)} {k.rainPastUnit})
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
              value={selectedRecordId}
              onChange={(e) => onSelectRecord(e.target.value)}
              disabled={loading && !isVerifiedSmoke}
            >
              <optgroup label={k.backendGroupLabel}>
                {caseOptions.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </optgroup>
              {areaSubbasins.length > 0 && (
                <optgroup label={k.areaGroupLabel}>
                  {areaSubbasins.map((sb, idx) => (
                    <option key={sb.area_id} value={`${AREA_BASIN_OPTION_PREFIX}${sb.area_id}`}>
                      {`${idx + 1}. ${sb.region_group} · ${sb.area_label}`}
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
          </div>

          {isCustomInline && inlineInput && onInlineInputChange && (
            <div className="inline-gefs-box" aria-label="Kishan custom rain inputs">
              <div className="inline-gefs-row">
                <div className="field">
                  <label htmlFor="kishan-gefs-lat">Lat (0.25°)</label>
                  <input
                    id="kishan-gefs-lat"
                    type="number"
                    step="0.25"
                    value={inlineInput.lat}
                    onChange={(e) =>
                      onInlineInputChange({
                        ...inlineInput,
                        lat: Number.parseFloat(e.target.value) || 26.5,
                      })
                    }
                  />
                </div>
                <div className="field">
                  <label htmlFor="kishan-gefs-lon">Lon (0.25°)</label>
                  <input
                    id="kishan-gefs-lon"
                    type="number"
                    step="0.25"
                    value={inlineInput.lon}
                    onChange={(e) =>
                      onInlineInputChange({
                        ...inlineInput,
                        lon: Number.parseFloat(e.target.value) || 88.75,
                      })
                    }
                  />
                </div>
                <div className="field">
                  <label htmlFor="kishan-gefs-lead">Lead Day</label>
                  <input
                    id="kishan-gefs-lead"
                    type="number"
                    min={1}
                    max={9}
                    value={inlineInput.lead_day}
                    onChange={(e) =>
                      onInlineInputChange({
                        ...inlineInput,
                        lead_day: Math.min(9, Math.max(1, Number.parseInt(e.target.value, 10) || 1)),
                      })
                    }
                  />
                </div>
              </div>
              <div className="inline-gefs-members">
                {(['c00', 'p01', 'p02', 'p03', 'p04'] as const).map((m) => (
                  <div className="field" key={m}>
                    <label htmlFor={`kishan-gefs-${m}`}>{m} mm</label>
                    <input
                      id={`kishan-gefs-${m}`}
                      type="number"
                      step="0.1"
                      min={0}
                      value={inlineInput.member_precip_mm[m]}
                      onChange={(e) => updateMember(m, e.target.value)}
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          <button
            type="button"
            className="btn btn--primary kishan-btn"
            onClick={onRefresh}
            disabled={loading && !isVerifiedSmoke}
          >
            <RefreshCw size={20} aria-hidden="true" />
            {loading && !isVerifiedSmoke ? t.checkingButton : k.checkButton}
          </button>

          <div className="kishan-basin-picker" data-testid="kishan-25-locations-picker">
            <div className="kishan-basin-picker-head">
              <strong>{k.areaGroupLabel}</strong>
              <span className="muted-note">{areaSubbasins.length} locations</span>
            </div>
            <div className="kishan-basin-grid" role="group" aria-label={k.areaGroupLabel}>
              {areaSubbasins.map((sb, idx) => {
                const optionValue = `${AREA_BASIN_OPTION_PREFIX}${sb.area_id}`;
                const isSelected = selectedRecordId === optionValue;
                const shortLabel = sb.area_label.replace(/\s*\([^)]*\)/g, '');
                return (
                  <button
                    key={sb.area_id}
                    type="button"
                    className={`kishan-basin-chip${isSelected ? ' kishan-basin-chip--active' : ''}`}
                    onClick={() => onSelectRecord(optionValue)}
                    disabled={loading}
                    title={sb.area_label}
                  >
                    {`${idx + 1}. ${shortLabel}`}
                  </button>
                );
              })}
            </div>
          </div>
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
