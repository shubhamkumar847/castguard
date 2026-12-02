import { Activity, Clock, Database, MapPin, ShieldCheck } from 'lucide-react';
import type { DataOrigin, HealthResponse, ReliabilityResponse } from '../types/reliability';
import { computeLeadHours, formatUtcTimestamp } from '../utils/formatters';

interface OverviewBarProps {
  response: ReliabilityResponse | null;
  health: HealthResponse | null;
  backendError: string | null;
  origin: DataOrigin;
  isStale: boolean;
}

export function OverviewBar({
  response,
  health,
  backendError,
  origin,
  isStale,
}: OverviewBarProps) {
  const leadHours = response ? computeLeadHours(response.issue_time, response.valid_time) : null;

  return (
    <section className="overview-grid" aria-label="System and forecast cycle overview">
      <div className="metric-tile">
        <span className="metric-tile__label">
          <MapPin size={12} aria-hidden="true" /> Selected Location / Basin
        </span>
        <span className="metric-tile__value">
          {response
            ? `${response.location.lat.toFixed(2)}°N, ${response.location.lon.toFixed(2)}°E`
            : '—'}
        </span>
        <span className="metric-tile__sub">Basin freeze: OPEN (prototype point)</span>
      </div>

      <div className="metric-tile">
        <span className="metric-tile__label">
          <Clock size={12} aria-hidden="true" /> Issue Time (t0)
        </span>
        <span className="metric-tile__value">
          {response ? formatUtcTimestamp(response.issue_time) : '—'}
        </span>
        <span className="metric-tile__sub">Verification excluded at t0</span>
      </div>

      <div className="metric-tile">
        <span className="metric-tile__label">
          <Clock size={12} aria-hidden="true" /> Valid Time & Lead
        </span>
        <span className="metric-tile__value">
          {response ? formatUtcTimestamp(response.valid_time) : '—'}
        </span>
        <span className="metric-tile__sub">
          {leadHours !== null ? `Lead: +${leadHours}h` : 'Lead unavailable'}
        </span>
      </div>

      <div className="metric-tile">
        <span className="metric-tile__label">
          <Database size={12} aria-hidden="true" /> Freshness & Mode
        </span>
        <span className="metric-tile__value">
          {isStale ? 'STALE CYCLE' : origin === 'MOCKED_UI_PREVIEW' ? 'UI PREVIEW' : 'SYNTHETIC REPLAY'}
        </span>
        <span className="metric-tile__sub">
          {isStale ? 'Cycle lags refresh window' : 'Deterministic replay path'}
        </span>
      </div>

      <div className="metric-tile">
        <span className="metric-tile__label">
          <Activity size={12} aria-hidden="true" /> Backend API Status
        </span>
        <span className="metric-tile__value">
          {origin === 'MOCKED_UI_PREVIEW' ? (
            <span className="pill pill--mocked">PREVIEW STANDBY</span>
          ) : health ? (
            <span className="pill pill--ok">
              <ShieldCheck size={12} aria-hidden="true" /> {health.status.toUpperCase()}
            </span>
          ) : backendError ? (
            <span className="pill pill--offline">OFFLINE</span>
          ) : (
            'CHECKING...'
          )}
        </span>
        <span className="metric-tile__sub">{health?.mode ?? 'http://127.0.0.1:8000'}</span>
      </div>
    </section>
  );
}
