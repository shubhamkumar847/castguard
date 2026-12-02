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
        <ShieldAlert size={16} aria-hidden="true" />
        <span>
          <strong>ADVISORY ONLY:</strong> <code>P(BUST)</code> = forecast-error probability (not
          flood probability).
        </span>
      </div>

      <div className="advisory-banner__pills">
        <span className={`pill ${isMocked ? 'pill--mocked' : 'pill--synthetic'}`}>
          <FlaskConical size={12} aria-hidden="true" />
          {isMocked ? 'MOCKED UI PREVIEW' : `DATA: ${fixtureType}`}
        </span>
        <span className="pill pill--advisory">
          <AlertTriangle size={12} aria-hidden="true" />
          TRAINING: {health?.model_training ?? 'NOT_AUTHORIZED'}
        </span>
        <span className="pill">INGESTION: {health?.live_ingestion ?? 'NOT_AUTHORIZED'}</span>
      </div>
    </section>
  );
}
