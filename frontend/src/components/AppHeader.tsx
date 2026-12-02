import { AlertTriangle, Contrast, Eye, Shield, Type } from 'lucide-react';
import { TRANSLATIONS, type LanguageCode, type LanguageStrings } from '../i18n/translations';
import type { AppScreen, HealthResponse, UserAudienceMode } from '../types/reliability';

interface AppHeaderProps {
  health: HealthResponse | null;
  language: LanguageCode;
  onLanguageChange: (lang: LanguageCode) => void;
  activeScreen: AppScreen;
  onScreenChange: (screen: AppScreen) => void;
  audienceMode: UserAudienceMode;
  onAudienceModeChange: (mode: UserAudienceMode) => void;
  largeText: boolean;
  onToggleLargeText: () => void;
  highContrast: boolean;
  onToggleHighContrast: () => void;
  t: LanguageStrings;
}

const SCREEN_ORDER: AppScreen[] = ['dashboard', 'history', 'provenance', 'methodology', 'research'];

export function AppHeader({
  health,
  language,
  onLanguageChange,
  activeScreen,
  onScreenChange,
  audienceMode,
  onAudienceModeChange,
  largeText,
  onToggleLargeText,
  highContrast,
  onToggleHighContrast,
  t,
}: AppHeaderProps) {
  const isSynthetic = !health || health.mode === 'synthetic_replay_only';

  return (
    <>
      <header className="top-header">
        <div className="brand-wrap">
          <Shield size={28} color="var(--brand-green)" aria-hidden="true" />
          <div>
            <div className="brand-title-row">
              <h1>CASTGUARD</h1>
              <span
                className={`mode-badge ${isSynthetic ? 'mode-badge--synthetic' : 'mode-badge--validated'}`}
                role="status"
                data-testid="permanent-mode-badge"
              >
                {isSynthetic ? t.modeSyntheticBadge : t.modeValidatedBadge}
              </span>
            </div>
            <p className="muted-note" style={{ fontSize: '0.88rem' }}>
              {t.subtitle}
            </p>
          </div>
        </div>

        <div className="header-controls">
          <div className="a11y-bar" role="group" aria-label={t.viewModeLabel}>
            <button
              type="button"
              className={`chip-btn ${audienceMode === 'officer' ? 'chip-btn--active' : ''}`}
              aria-pressed={audienceMode === 'officer'}
              onClick={() => onAudienceModeChange('officer')}
            >
              <Eye size={15} aria-hidden="true" />
              {t.officerModeLabel}
            </button>
            <button
              type="button"
              className={`chip-btn ${audienceMode === 'hydrologist' ? 'chip-btn--active' : ''}`}
              aria-pressed={audienceMode === 'hydrologist'}
              onClick={() => onAudienceModeChange('hydrologist')}
            >
              <Eye size={15} aria-hidden="true" />
              {t.hydrologistModeLabel}
            </button>
            <button
              type="button"
              className={`chip-btn ${largeText ? 'chip-btn--active' : ''}`}
              aria-pressed={largeText}
              onClick={onToggleLargeText}
            >
              <Type size={15} aria-hidden="true" />
              {t.largeTextLabel}
            </button>
            <button
              type="button"
              className={`chip-btn ${highContrast ? 'chip-btn--active' : ''}`}
              aria-pressed={highContrast}
              onClick={onToggleHighContrast}
            >
              <Contrast size={15} aria-hidden="true" />
              {t.highContrastLabel}
            </button>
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
        </div>
      </header>

      <nav className="screen-nav" aria-label="CASTGUARD sections">
        {SCREEN_ORDER.map((screen) => (
          <button
            key={screen}
            type="button"
            className={`nav-tab ${activeScreen === screen ? 'nav-tab--active' : ''}`}
            aria-current={activeScreen === screen ? 'page' : undefined}
            onClick={() => onScreenChange(screen)}
          >
            {t.nav[screen]}
          </button>
        ))}
      </nav>

      {t.isDraft && (
        <div className="draft-banner" role="status" data-testid="draft-translation-notice">
          <AlertTriangle size={18} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
          <span>{t.draftNotice}</span>
        </div>
      )}

      <div className="disclaimer-strip" role="note" data-testid="mandatory-disclaimer-strip">
        <strong>IMD / CWC:</strong> {t.disclaimerStrip}{' '}
        <a href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer">
          IMD Portal
        </a>
        {' · '}
        <a href="https://ffs.india-water.gov.in/" target="_blank" rel="noreferrer">
          CWC Flood Forecast
        </a>
      </div>
    </>
  );
}
