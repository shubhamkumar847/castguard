import { useState } from 'react';
import { History } from 'lucide-react';
import coverageReport from '../../../data/DATASET_V1_COVERAGE_REPORT.json';
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type { CaseHistoryRow, HealthResponse, ReliabilityResponse } from '../types/reliability';
import {
  formatDualTimestamp,
  formatMissingMm,
  resolveReliabilityDecision,
} from '../utils/formatters';

interface ScreenCaseHistoryProps {
  cases: string[];
  activeResponse: ReliabilityResponse | null;
  health: HealthResponse | null;
}

export function ScreenCaseHistory({ cases, activeResponse, health }: ScreenCaseHistoryProps) {
  const [filter, setFilter] = useState<'all' | 'real' | 'synthetic'>('all');
  const smoke = provenanceManifest.provisional_smoke_test_result;
  const smokeValidEnd = smoke.valid_period_utc.split('/')[1] ?? smoke.valid_period_utc;
  const smokeDates = formatDualTimestamp(smokeValidEnd);

  const syntheticRows: CaseHistoryRow[] = (cases.length > 0 ? cases : ['CASE-TEESTA-DEMO-001']).map((caseId) => {
    const matchesActive = activeResponse && activeResponse.case_id === caseId;
    const validDual =
      matchesActive && activeResponse.valid_time
        ? formatDualTimestamp(activeResponse.valid_time)
        : matchesActive && activeResponse.decision_timestamp_utc
          ? formatDualTimestamp(activeResponse.decision_timestamp_utc)
          : { utc: 'GEFSv12 synthetic / C4-C5 ABSTAIN', ist: '—' };
    const decision = matchesActive
      ? resolveReliabilityDecision(activeResponse, health)
      : null;

    return {
      id: caseId,
      dateUtc: validDual.utc,
      windowSummary: validDual.ist,
      forecastMm: null,
      observedMm: null,
      signedErrorMm: null,
      signal: decision ? decision.effectiveState : 'ABSTAIN',
      signalNote: decision?.wasOverriddenToAbstain
        ? `ABSTAIN (synthetic demo; raw backend=${decision.rawBackendState})`
        : 'ABSTAIN (synthetic demo)',
      sourceLabel: 'SYNTHETIC_REPLAY_ONLY',
      recordKind: 'SYNTHETIC_REPLAY',
    };
  });

  const realSmokeRow: CaseHistoryRow = {
    id: smoke.case_id,
    dateUtc: smokeDates.utc,
    windowSummary: `${smokeDates.ist} (+3 to +27 h)`,
    forecastMm: smoke.forecast_value_mm,
    observedMm: smoke.observed_value_mm,
    signedErrorMm: smoke.continuous_error_mm,
    signal: 'ABSTAIN',
    signalNote: 'ABSTAIN (bust threshold OPEN_UNSET)',
    sourceLabel: 'NOAA GEFSv12 c00 + IMD 0.25°',
    recordKind: 'REAL_VERIFIED_RETROSPECTIVE',
  };

  const allRows: CaseHistoryRow[] = [realSmokeRow, ...syntheticRows];
  const visibleRows = allRows.filter((row) => {
    if (filter === 'real') return row.recordKind === 'REAL_VERIFIED_RETROSPECTIVE';
    if (filter === 'synthetic') return row.recordKind === 'SYNTHETIC_REPLAY';
    return true;
  });

  const yearlyRows = Object.entries(coverageReport.by_year);

  return (
    <div className="sci-shell">
      <section className="card" aria-label="Chronological case history table">
        <div className="sci-card-head">
          <div>
            <h2>
              <History size={19} aria-hidden="true" /> Screen 2 — Chronological Case History
            </h2>
            <p className="muted-note">
              Clearly separates real verified point-scale records from synthetic API replay cases.
              Missing fields display <code>—</code> (never <code>0 mm</code>).
            </p>
          </div>
          <div className="sci-tabs" role="group" aria-label="Filter case history source">
            <button
              type="button"
              className={`btn btn--inline ${filter === 'all' ? 'btn--tab-active' : ''}`}
              onClick={() => setFilter('all')}
            >
              All ({allRows.length})
            </button>
            <button
              type="button"
              className={`btn btn--inline ${filter === 'real' ? 'btn--tab-active' : ''}`}
              onClick={() => setFilter('real')}
            >
              Real Verified (1)
            </button>
            <button
              type="button"
              className={`btn btn--inline ${filter === 'synthetic' ? 'btn--tab-active' : ''}`}
              onClick={() => setFilter('synthetic')}
            >
              Synthetic Replay ({syntheticRows.length})
            </button>
          </div>
        </div>

        <div className="table-wrap">
          <table className="sci-table" data-testid="case-history-table">
            <thead>
              <tr>
                <th>Case ID</th>
                <th>Valid End (UTC / IST)</th>
                <th>Forecast (mm)</th>
                <th>Observed (mm)</th>
                <th>Signed Error</th>
                <th>Signal Issued</th>
                <th>Data Class</th>
              </tr>
            </thead>
            <tbody>
              {visibleRows.map((row) => (
                <tr key={row.id}>
                  <td className="mono">{row.id}</td>
                  <td>
                    <div>{row.dateUtc}</div>
                    <div className="sub-detail">{row.windowSummary}</div>
                  </td>
                  <td className="mono">{formatMissingMm(row.forecastMm, '— (not rainfall)')}</td>
                  <td className="mono">{formatMissingMm(row.observedMm, '— (unavailable)')}</td>
                  <td className="mono">{formatMissingMm(row.signedErrorMm, '—')}</td>
                  <td>
                    <span className={`state-pill state-pill--compact state-pill--${row.signal}`}>
                      {row.signal === 'ABSTAIN' ? '– ' : row.signal === 'CAUTION' ? '⚠ ' : '✓ '}
                      {row.signalNote}
                    </span>
                  </td>
                  <td>
                    <span
                      className={`record-kind-pill ${
                        row.recordKind === 'REAL_VERIFIED_RETROSPECTIVE'
                          ? 'record-kind-pill--real'
                          : 'record-kind-pill--synthetic'
                      }`}
                    >
                      {row.recordKind === 'REAL_VERIFIED_RETROSPECTIVE'
                        ? 'REAL VERIFIED DATA'
                        : 'SYNTHETIC REPLAY'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card" aria-label="Dataset v1 annual verification archive">
        <div className="sci-card-head">
          <div>
            <h2>Chronological Verification Archive (dataset_v1 · 2010–2019 Jun–Sep)</h2>
            <p className="muted-note">
              Single grid point <code>point: 26.5°N, 88.75°E</code> · Total matched clean days:{' '}
              <strong>{coverageReport.coverage.included_clean_cases}</strong> (excluded:{' '}
              {coverageReport.coverage.excluded_cases}). Individual daily parquet rows stay offline
              in local data storage and are summarized here faithfully.
            </p>
          </div>
        </div>

        <div className="table-wrap">
          <table className="sci-table">
            <thead>
              <tr>
                <th>Season Year</th>
                <th>Split</th>
                <th>Scheduled Days</th>
                <th>Clean Included</th>
                <th>Excluded</th>
                <th>Data Class</th>
              </tr>
            </thead>
            <tbody>
              {yearlyRows.map(([yr, info]) => (
                <tr key={yr}>
                  <td className="mono">{yr} (Jun–Sep)</td>
                  <td className="mono">{info.split}</td>
                  <td className="mono">{info.scheduled}</td>
                  <td className="mono">{info.included}</td>
                  <td className="mono">{info.excluded}</td>
                  <td>
                    <span className="record-kind-pill record-kind-pill--real">
                      REAL VERIFIED ARCHIVE
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
