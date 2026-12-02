import { Info, Shield } from 'lucide-react';
import type { HealthResponse } from '../types/reliability';

interface FarmerHeaderProps {
  health: HealthResponse | null;
}

export function FarmerHeader({ health }: FarmerHeaderProps) {
  return (
    <>
      <header className="top-header">
        <div className="brand-wrap">
          <Shield size={26} color="#146c43" aria-hidden="true" />
          <div>
            <h1>CASTGUARD</h1>
            <p className="muted-note" style={{ fontSize: '0.85rem' }}>
              Forecast reliability check
            </p>
          </div>
        </div>

        <div className="lang-box">
          <label htmlFor="language-select">Language</label>
          <select
            id="language-select"
            defaultValue="en"
            aria-describedby="language-note"
          >
            <option value="en">English</option>
            <option value="hi" disabled>
              हिन्दी (Hindi — review pending)
            </option>
            <option value="bn" disabled>
              বাংলা (Bengali — review pending)
            </option>
            <option value="ne" disabled>
              नेपाली (Nepali — review pending)
            </option>
          </select>
        </div>
      </header>

      <p id="language-note" className="muted-note" style={{ fontSize: '0.82rem', marginTop: '-8px' }}>
        Hindi, Bengali, and Nepali translations will be enabled after native accuracy review.
      </p>

      <div className="notice-banner" role="note" aria-label="Synthetic prototype notice">
        <Info size={20} color="#146c43" aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
        <span>
          <strong>Synthetic demo replay only</strong> — this prototype does{' '}
          <strong>not</strong> use live weather data, predict rain/flooding, or issue official
          warnings.{' '}
          {health
            ? `Mode: ${health.mode} (training: ${health.model_training}).`
            : 'Model training and live ingestion are not authorized.'}
        </span>
      </div>
    </>
  );
}
