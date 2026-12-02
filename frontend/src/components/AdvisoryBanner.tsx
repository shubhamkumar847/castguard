import { AlertTriangle, FlaskConical, ShieldAlert } from 'lucide-react';
import type { DataOrigin, HealthResponse } from '../types/reliability';

interface AdvisoryBannerProps {
  origin: DataOrigin;
  fixtureType: string;
  health: HealthResponse | null;
}

export function AdvisoryBanner({ origin, fixtureType, health }: AdvisoryBannerProps) {
  const isMocked = origin === 'MOCKED_UI_PREVIEW';

  return (
    <section className="advisory-banner" aria-label="Advisory and provenance notice">
      <div className="advisory-banner__lead">
        <ShieldAlert size={18} aria-hidden="true" />
        <span>
          <strong>ADVISORY ONLY:</strong> CASTGUARD evaluates <em>forecast reliability</em> (
          <code>P(BUST)</code> = forecast-error probability). It does <strong>not</strong> predict
          flood probability or issue official warnings.
        </span>
      </div>

      <div className="advisory-banner__pills">
        <span className={`pill ${isMocked ? 'pill--mocked' : 'pill--synthetic'}`}>
          <FlaskConical size={13} aria-hidden="true" />
          {isMocked ? 'MOCKED UI PREVIEW' : `DATA: ${fixtureType}`}
        </span>
        <span className="pill pill--advisory">
          <AlertTriangle size={13} aria-hidden="true" />
          MODEL TRAINING: {health?.model_training ?? 'NOT_AUTHORIZED'}
        </span>
        <span className="pill">LIVE INGESTION: {health?.live_ingestion ?? 'NOT_AUTHORIZED'}</span>
      </div>
    </section>
  );
}
