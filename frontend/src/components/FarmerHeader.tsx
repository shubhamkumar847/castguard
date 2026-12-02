import { AlertTriangle, Info, Shield } from 'lucide-react';
import { TRANSLATIONS, type LanguageCode, type LanguageStrings } from '../i18n/translations';
import type { HealthResponse } from '../types/reliability';

interface FarmerHeaderProps {
  health: HealthResponse | null;
  language: LanguageCode;
  onLanguageChange: (lang: LanguageCode) => void;
  t: LanguageStrings;
}

export function FarmerHeader({
  health,
  language,
  onLanguageChange,
  t,
}: FarmerHeaderProps) {
  return (
    <>
      <header className="top-header">
        <div className="brand-wrap">
          <Shield size={26} color="#146c43" aria-hidden="true" />
          <div>
            <h1>CASTGUARD</h1>
            <p className="muted-note" style={{ fontSize: '0.85rem' }}>
              {t.subtitle}
            </p>
          </div>
        </div>

        <div className="lang-box">
          <label htmlFor="language-select">{t.languageLabel}</label>
          <select
            id="language-select"
            value={language}
            onChange={(e) => onLanguageChange(e.target.value as LanguageCode)}
          >
            {(Object.keys(TRANSLATIONS) as LanguageCode[]).map((code) => (
              <option key={code} value={code}>
                {TRANSLATIONS[code].nativeLabel}
              </option>
            ))}
          </select>
        </div>
      </header>

      {t.isDraft && (
        <div className="draft-banner" role="status" data-testid="draft-translation-notice">
          <AlertTriangle size={18} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{t.draftNotice}</span>
        </div>
      )}

      <div className="notice-banner" role="note" aria-label="Synthetic prototype notice">
        <Info size={20} color="#146c43" aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
        <span>
          <strong>{t.syntheticPrefix}</strong> — {t.syntheticBody}{' '}
          {health
            ? `Mode: ${health.mode} (training: ${health.model_training}).`
            : 'Model training and live ingestion are not authorized.'}
        </span>
      </div>
    </>
  );
}
