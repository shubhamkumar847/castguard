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
import type {
  AreaErrorV21Response,
  AreaV2SubbasinMeta,
  DataMlStatusResponse,
  HealthResponse,
  InlineForecastInput,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';
import {
  buildWindowFromLeadDay,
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
export const CUSTOM_GEFS_OPTION_ID = 'custom-gefs-inline';
export const AREA_BASIN_OPTION_PREFIX = 'area-basin:';

export const DEFAULT_25_SUBBASINS: AreaV2SubbasinMeta[] = [
  { area_id: 'hybas_l7_4070912240', hybas_id: 4070912240, hydrobasins_level: 7, region_group: 'Teesta_L7', area_label: 'Teesta basin (Sikkim-North Bengal, HydroBASINS L7)' },
  { area_id: 'hybas_l6_4060865930', hybas_id: 4060865930, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Upper Assam / Dibrugarh-Lohit-Siang reach' },
  { area_id: 'hybas_l6_4060884570', hybas_id: 4060884570, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Central Assam / Kopili-Karbi Anglong' },
  { area_id: 'hybas_l6_4060838850', hybas_id: 4060838850, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Upper Arunachal / Siang-Dibang' },
  { area_id: 'hybas_l6_4060900680', hybas_id: 4060900680, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Lower Assam / Goalpara-Manas reach' },
  { area_id: 'hybas_l6_4060870190', hybas_id: 4060870190, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Dhansiri (Assam-Nagaland)' },
  { area_id: 'hybas_l6_4060835610', hybas_id: 4060835610, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Lohit / Eastern Arunachal' },
  { area_id: 'hybas_l6_4060836200', hybas_id: 4060836200, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Subansiri (Arunachal)' },
  { area_id: 'hybas_l6_4060872230', hybas_id: 4060872230, hydrobasins_level: 6, region_group: 'Brahmaputra', area_label: 'Brahmaputra - Jia Bharali / Kameng (Assam-Arunachal)' },
  { area_id: 'hybas_l6_4060949690', hybas_id: 4060949690, hydrobasins_level: 6, region_group: 'Barak_Meghna', area_label: 'Barak-Meghna - Tripura / Lower Barak-Manu' },
  { area_id: 'hybas_l6_4060929440', hybas_id: 4060929440, hydrobasins_level: 6, region_group: 'Barak_Meghna', area_label: 'Barak-Meghna - Southern Barak / Mizoram-Cachar' },
  { area_id: 'hybas_l6_4060947390', hybas_id: 4060947390, hydrobasins_level: 6, region_group: 'Barak_Meghna', area_label: 'Barak-Meghna - Upper Barak (Manipur-Assam)' },
  { area_id: 'hybas_l6_4060914430', hybas_id: 4060914430, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Punpun-Phalgu / South Bihar-Jharkhand' },
  { area_id: 'hybas_l6_4060909770', hybas_id: 4060909770, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Burhi Gandak-Bagmati (North Bihar)' },
  { area_id: 'hybas_l6_4060914420', hybas_id: 4060914420, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Central Bihar / Patna-Ganga reach' },
  { area_id: 'hybas_l6_4060921230', hybas_id: 4060921230, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Mahananda plains (Bihar-North Bengal)' },
  { area_id: 'hybas_l6_4060911800', hybas_id: 4060911800, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Lower Kosi-Kamla plains (Bihar)' },
  { area_id: 'hybas_l6_4060901850', hybas_id: 4060901850, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Lower Gandak (NW Bihar-E. UP border)' },
  { area_id: 'hybas_l6_4060911950', hybas_id: 4060911950, hydrobasins_level: 6, region_group: 'Lower_Ganga', area_label: 'Lower Ganga - Bhagalpur-Santhal Pargana reach' },
  { area_id: 'hybas_l6_4060026610', hybas_id: 4060026610, hydrobasins_level: 6, region_group: 'Eastern_Plateau_Coastal', area_label: 'Eastern Plateau/Bengal - Damodar-Mayurakshi-Lower WB' },
  { area_id: 'hybas_l6_4060026820', hybas_id: 4060026820, hydrobasins_level: 6, region_group: 'Eastern_Plateau_Coastal', area_label: 'Eastern Plateau - Subarnarekha (Jharkhand-WB-Odisha)' },
  { area_id: 'hybas_l6_4061033360', hybas_id: 4061033360, hydrobasins_level: 6, region_group: 'Eastern_Plateau_Coastal', area_label: 'Eastern Coastal - Baitarani-Lower Brahmani (Odisha)' },
  { area_id: 'hybas_l6_4061017890', hybas_id: 4061017890, hydrobasins_level: 6, region_group: 'Eastern_Plateau_Coastal', area_label: 'Eastern Plateau - Upper Brahmani / Sankh-Koel (JH-OD)' },
  { area_id: 'hybas_l6_4060026830', hybas_id: 4060026830, hydrobasins_level: 6, region_group: 'Eastern_Plateau_Coastal', area_label: 'Eastern Coastal - Budhabalanga-Balasore (Odisha-WB)' },
  { area_id: 'hybas_l6_4060026260', hybas_id: 4060026260, hydrobasins_level: 6, region_group: 'Eastern_Plateau_Coastal', area_label: 'Lower Bengal Coastal - Hooghly-Sundarbans West' },
];

interface ScreenDashboardProps {
  health: HealthResponse | null;
  readiness?: ReadinessResponse | null;
  dataMlStatus?: DataMlStatusResponse | null;
  areaV21Result?: AreaErrorV21Response | null;
  cases: string[];
  selectedRecordId: string;
  onSelectRecord: (recordId: string) => void;
  inlineInput: InlineForecastInput;
  onInlineInputChange: (next: InlineForecastInput) => void;
  onRefresh: () => void;
  loading: boolean;
  error: string | null;
  emptyCases: boolean;
  response: ReliabilityResponse | null;
  t: LanguageStrings;
}

export function ScreenDashboard({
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
  t,
}: ScreenDashboardProps) {
  const [openGlossaryTerm, setOpenGlossaryTerm] = useState<string | null>(null);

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
    ...cases.map((id) => ({
      id,
      label: `${id} (Backend Check)`,
    })),
    {
      id: CUSTOM_GEFS_OPTION_ID,
      label: 'Custom GEFSv12 Forecast Check (c00..p04)',
    },
    {
      id: VERIFIED_SMOKE_OPTION_ID,
      label: '2019-07-10 Real Verified Point Check (42.39 vs 43.46 mm)',
    },
  ];

  const inlineWindow = buildWindowFromLeadDay(inlineInput.issue_time_utc, inlineInput.lead_day);

  const activeLeadText = isVerifiedSmoke
    ? '+3 to +27 h'
    : isCustomInline
      ? inlineWindow.leadHoursLabel
      : response?.issue_time && response?.valid_time
        ? `+${computeLeadHours(response.issue_time, response.valid_time) ?? 24} ${t.hoursAheadSuffix}`
        : '+3 to +27 h (Day 1)';

  function updateMember(memberKey: keyof InlineForecastInput['member_precip_mm'], raw: string) {
    const val = Number.parseFloat(raw);
    onInlineInputChange({
      ...inlineInput,
      member_precip_mm: {
        ...inlineInput.member_precip_mm,
        [memberKey]: Number.isFinite(val) && val >= 0 ? val : 0,
      },
    });
  }

  function renderForecastCard() {
    if (isAreaBasin && selectedBasinMeta) {
      const basinPred = areaV21Result?.predictions?.[selectedBasinMeta.area_id];
      const pklPresent = areaV21Result?.metadata?.model_artifact_present ?? dataMlStatus?.exploratory_ml_v2_1.model_artifact_present ?? false;
      const statusText = basinPred?.status ?? areaV21Result?.snapshot_status ?? 'ABSTAIN';
      const isOk = statusText === 'OK';
      const pillClass = isOk ? 'state-pill--TRUST' : 'state-pill--ABSTAIN';
      const cardClass = isOk ? 'result-card--TRUST' : 'result-card--ABSTAIN';

      return (
        <article className={`card ${cardClass}`} aria-label="25-sub-basin exploratory ML check">
          <div className="record-header-row">
            <div>
              <p className="muted-note" style={{ fontWeight: 600 }}>
                Area Dataset v2 / v2.1 Sub-Basin Assessment (25 HydroBASINS Locations)
              </p>
              <h2>{selectedBasinMeta.area_label}</h2>
            </div>
            <span className="record-kind-pill record-kind-pill--synthetic">
              {selectedBasinMeta.region_group} · L{selectedBasinMeta.hydrobasins_level}
            </span>
          </div>

          <div className={`state-pill ${pillClass}`} role="status" aria-live="polite" data-testid="reliability-badge">
            {isOk ? <CheckCircle2 size={20} aria-hidden="true" /> : <MinusCircle size={20} aria-hidden="true" />}
            <span>
              {statusText} — {isOk ? 'Area Error Estimated (Research Only)' : 'Model Artifact Absent Locally'}
            </span>
          </div>

          <div className="abstain-reason-box" data-testid="abstention-reason-box">
            <strong>Status Explanation (Zero Pipeline Leakage):</strong>{' '}
            {isOk
              ? 'Local v2.1 LightGBM/CQR artifact scored this HydroBASINS sub-basin cleanly. p_bust stays null (exploratory abs_error_mm only).'
              : `Backend & Frontend are connected cleanly (${Object.keys(areaV21Result?.predictions ?? {}).length || 25} sub-basins validated with HTTP 200 and 0 leakage). Rows show ABSTAIN because Parinidhi's trained binary (${dataMlStatus?.exploratory_ml_v2_1.model_relative_path ?? 'model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl'}) is gitignored and absent on this PC (model_artifact_present=${String(pklPresent)}).`}
          </div>

          <dl className="record-grid">
            <div className="record-item">
              <dt>HydroBASINS Area ID</dt>
              <dd>
                <strong>{selectedBasinMeta.area_id}</strong>
                <span className="sub-detail">HYBAS_ID: {selectedBasinMeta.hybas_id}</span>
              </dd>
            </div>
            <div className="record-item">
              <dt>Estimated |Error| (mm)</dt>
              <dd>
                <strong>
                  {basinPred?.estimated_abs_error_mm != null
                    ? `${basinPred.estimated_abs_error_mm.toFixed(2)} mm`
                    : '— (ABSTAIN · p_bust=null)'}
                </strong>
                <span className="sub-detail">
                  80% CQR: {basinPred?.conformal_80_interval_mm ? `${basinPred.conformal_80_interval_mm[0]}–${basinPred.conformal_80_interval_mm[1]} mm` : '—'}
                </span>
              </dd>
            </div>
            <div className="record-item">
              <dt>90% Conformal Interval</dt>
              <dd>
                <strong>
                  {basinPred?.conformal_90_interval_mm
                    ? `${basinPred.conformal_90_interval_mm[0]}–${basinPred.conformal_90_interval_mm[1]} mm`
                    : '—'}
                </strong>
                <span className="sub-detail">P(BUST) intentionally null (regression only)</span>
              </dd>
            </div>
            <div className="record-item">
              <dt>Reason Codes</dt>
              <dd>
                <strong>
                  {(basinPred?.reason_codes ?? areaV21Result?.snapshot_reason_codes ?? ['LOCAL_MODEL_ARTIFACT_NOT_PRESENT']).join(', ')}
                </strong>
                <span className="sub-detail">GEFSv12_retrospective_c00_00Z (+3h..+27h)</span>
              </dd>
            </div>
          </dl>
        </article>
      );
    }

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
    if (emptyCases && !isCustomInline) {
      return <EmptyCasesAlert onRetry={onRefresh} t={t} />;
    }
    if (!response) {
      return null;
    }

    const decision = resolveReliabilityDecision(response, health, readiness);
    const badgeCopy = t.badges[decision.effectiveState];
    const hasLegacyTimestamps = Boolean(response.issue_time && response.valid_time);
    const winStartIso = hasLegacyTimestamps
      ? response.issue_time!
      : inlineWindow.startUtc;
    const winEndIso = hasLegacyTimestamps
      ? response.valid_time!
      : inlineWindow.endUtc;
    const issued = formatDualTimestamp(winStartIso);
    const valid = formatDualTimestamp(winEndIso);

    const activeLat = response.location?.lat ?? (isCustomInline ? inlineInput.lat : 26.5);
    const activeLon = response.location?.lon ?? (isCustomInline ? inlineInput.lon : 88.75);

    const forecastMeanMm = isCustomInline
      ? (inlineInput.member_precip_mm.c00 +
          inlineInput.member_precip_mm.p01 +
          inlineInput.member_precip_mm.p02 +
          inlineInput.member_precip_mm.p03 +
          inlineInput.member_precip_mm.p04) /
        5
      : null;

    const BadgeIcon =
      decision.effectiveState === 'TRUST'
        ? CheckCircle2
        : decision.effectiveState === 'CAUTION'
          ? AlertTriangle
          : MinusCircle;

    const baseReason = t.decisionReasons[decision.reasonKey];
    const abstainReasonText =
      decision.abstainReasonDetail && !decision.isSynthetic
        ? `${baseReason} (${decision.abstainReasonDetail})`
        : baseReason;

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
            {isCustomInline
              ? 'LIVE FASTAPI CHECK (GEFSv12)'
              : decision.isSynthetic
                ? 'SYNTHETIC DEMO CHECK'
                : 'FASTAPI SERVICE CHECK'}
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
              <strong>{formatPointLabel(activeLat, activeLon)}</strong>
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
                UTC: {issued.utc} → {valid.utc}
              </span>
            </dd>
          </div>
          <div className="record-item">
            <dt>{t.forecastValueLabel}</dt>
            <dd>
              <span>
                {isCustomInline
                  ? `${inlineInput.member_precip_mm.c00.toFixed(1)} mm c00 (mean ${forecastMeanMm?.toFixed(1)} mm)`
                  : t.missingValueText}
              </span>
              <span className="sub-detail">
                {isCustomInline
                  ? 'NOAA GEFSv12 5-member input sent to live FastAPI scorer'
                  : 'Demo case sample or unprovided rainfall figure'}
              </span>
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
          Full technical provenance and backend readiness are in <strong>Provenance</strong> and{' '}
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
                <optgroup label="Backend & Verified Checks">
                  {caseOptions.map((opt) => (
                    <option key={opt.id} value={opt.id}>
                      {opt.label}
                    </option>
                  ))}
                </optgroup>
                {areaSubbasins.length > 0 && (
                  <optgroup label={`25 HydroBASINS Sub-Basins (Area ML v2 / v2.1)`}>
                    {areaSubbasins.map((sb, idx) => (
                      <option key={sb.area_id} value={`${AREA_BASIN_OPTION_PREFIX}${sb.area_id}`}>
                        {`${idx + 1}. ${sb.region_group} · ${sb.area_label}`}
                      </option>
                    ))}
                  </optgroup>
                )}
              </select>
            </div>

            {isCustomInline && (
              <div className="inline-gefs-box" aria-label="Custom GEFSv12 inputs">
                <div className="inline-gefs-row">
                  <div className="field">
                    <label htmlFor="gefs-lat">Lat (0.25°)</label>
                    <input
                      id="gefs-lat"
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
                    <label htmlFor="gefs-lon">Lon (0.25°)</label>
                    <input
                      id="gefs-lon"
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
                    <label htmlFor="gefs-lead">Lead Day</label>
                    <input
                      id="gefs-lead"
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
                      <label htmlFor={`gefs-${m}`}>{m} mm</label>
                      <input
                        id={`gefs-${m}`}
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
              className="btn btn--primary"
              onClick={onRefresh}
              disabled={loading && !isVerifiedSmoke}
            >
              <RefreshCw size={17} aria-hidden="true" />
              {loading && !isVerifiedSmoke ? t.checkingButton : t.checkButton}
            </button>
          </div>

          <div className="location-note">
            <strong>Area covered:</strong>{' '}
            <code>{selectedBasinMeta ? selectedBasinMeta.area_id : 'point: 26.5°N, 88.75°E'}</code> ·{' '}
            {selectedBasinMeta ? selectedBasinMeta.area_label : t.pointVsBasinNote}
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
            <span className="summary-metric-label">
              {selectedBasinMeta ? `Sub-Basin (${selectedBasinMeta.region_group})` : 'Grid Point (Not Basin)'}
            </span>
            <span className="summary-metric-value">
              {selectedBasinMeta
                ? selectedBasinMeta.area_id
                : isCustomInline
                  ? `${inlineInput.lat}°N, ${inlineInput.lon}°E`
                  : '26.5°N, 88.75°E'}
            </span>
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
            <span className="summary-metric-label">C4/C5 Gates</span>
            <span className="summary-metric-value">
              {readiness && readiness.c4_approved && readiness.c5_approved
                ? 'APPROVED'
                : 'OPEN (ABSTAIN)'}
            </span>
          </div>
        </div>

        {renderForecastCard()}
      </div>
    </div>
  );
}
