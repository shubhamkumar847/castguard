import { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Clock,
  Compass,
  Contrast,
  Crosshair,
  Database,
  Eye,
  History,
  Menu,
  Radio,
  ShieldAlert,
  ShieldCheck,
  Type,
  X,
} from 'lucide-react';
import { TRANSLATIONS, type LanguageCode, type LanguageStrings } from '../i18n/translations';
import type { AppScreen, HealthResponse, UserAudienceMode } from '../types/reliability';

interface AppHeaderProps {
  health: HealthResponse | null;
  utcClock: string;
  istClock: string;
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

const SCREEN_CONFIG: Array<{
  id: AppScreen;
  Icon: typeof Crosshair;
  badge?: string;
}> = [
  { id: 'dashboard', Icon: Crosshair },
  { id: 'history', Icon: History },
  { id: 'provenance', Icon: Database },
  { id: 'methodology', Icon: Compass },
  { id: 'research', Icon: BarChart3, badge: 'v1' },
];

export function AppHeader({
  health,
  utcClock,
  istClock,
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
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const isSynthetic = !health || health.mode === 'synthetic_replay_only';
  const isOnline = health?.status === 'ok';

  function handleSelectScreen(screen: AppScreen) {
    onScreenChange(screen);
    setMobileMenuOpen(false);
  }

  return (
    <>
      <header className="agency-banner" role="banner">
        <div className="agency-top-strip">
          <div className="agency-top-left">
            <span className="agency-seal-text">CASTGUARD WORKSTATION</span>
            <span className="agency-divider" aria-hidden="true">
              •
            </span>
            <span className="agency-sub-text">
              IMD &amp; CWC SUPPORT PROTOTYPE (DOES NOT ISSUE FORECASTS OR WARNINGS)
            </span>
          </div>
          <div className="agency-top-right">
            <span className="agency-telemetry-chip">
              <Radio size={11} className="telemetry-icon text-accent" aria-hidden="true" />
              <span className="telemetry-key">POINT:</span> 26.5°N, 88.75°E (0.25°)
            </span>
            <span className="agency-telemetry-chip">
              <ShieldCheck size={11} className="telemetry-icon text-accent" aria-hidden="true" />
              <span className="telemetry-key">NWP:</span> GEFSv12 c00
            </span>
            <span className="agency-telemetry-chip">
              <Activity size={11} className="telemetry-icon text-accent" aria-hidden="true" />
              <span className="telemetry-key">P(BUST):</span> WITHHELD (ABSTAIN)
            </span>
          </div>
        </div>

        <div className="agency-main-bar">
          <div className="brand-group">
            <div className="brand-icon-wrapper">
              <ShieldAlert size={24} className="brand-icon" aria-hidden="true" />
            </div>
            <div className="brand-text-block">
              <div className="brand-title-row">
                <span className="brand-title">CASTGUARD</span>
                <span
                  className="release-tag"
                  role="status"
                  data-testid="permanent-mode-badge"
                >
                  {isSynthetic ? t.modeSyntheticBadge : t.modeValidatedBadge}
                </span>
              </div>
              <span className="brand-subtitle">{t.subtitle}</span>
            </div>
          </div>

          <div className="header-status-group">
            <span className="status-badge" role="status" aria-label="Gateway Status">
              <span className={`status-dot ${isOnline ? '' : 'offline'}`} aria-hidden="true" />
              <span>{isOnline ? 'GATEWAY LIVE' : 'GATEWAY OFFLINE'}</span>
            </span>
            <span className="status-badge status-role">
              <span>
                ROLE: {audienceMode === 'officer' ? 'OFFICER' : 'HYDROLOGIST'}
              </span>
            </span>
            <span className="status-badge status-utc">
              <Clock size={13} color="#02bfe7" aria-hidden="true" />
              <span>UTC:</span> {utcClock || '--:--:--'}
              <span>· IST:</span> {istClock || '--:--'}
            </span>
          </div>
        </div>
      </header>

      <nav className="dropdown-nav" aria-label="CASTGUARD sections">
        <div className="mobile-nav-header">
          <button
            type="button"
            className="mobile-menu-btn"
            onClick={() => setMobileMenuOpen((v) => !v)}
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X size={17} /> : <Menu size={17} />}
            <span>Workstation Navigation</span>
          </button>
          <span className="mobile-current-view">{t.nav[activeScreen]}</span>
        </div>

        <div className={`nav-items-container ${mobileMenuOpen ? 'mobile-open' : ''}`}>
          <div className="nav-tabs-strip">
            {SCREEN_CONFIG.map(({ id, Icon, badge }) => (
              <button
                key={id}
                type="button"
                className={`nav-tab ${activeScreen === id ? 'nav-tab--active' : ''}`}
                aria-current={activeScreen === id ? 'page' : undefined}
                onClick={() => handleSelectScreen(id)}
              >
                <Icon size={15} className="nav-tab-icon" aria-hidden="true" />
                <span>{t.nav[id]}</span>
                {badge && <span className="nav-badge">{badge}</span>}
              </button>
            ))}
          </div>

          <div className="nav-utilities-group">
            <div role="group" aria-label={t.viewModeLabel} style={{ display: 'flex', gap: '6px' }}>
              <button
                type="button"
                className={`chip-btn ${audienceMode === 'officer' ? 'chip-btn--active' : ''}`}
                aria-pressed={audienceMode === 'officer'}
                onClick={() => onAudienceModeChange('officer')}
              >
                <Eye size={14} aria-hidden="true" />
                {t.officerModeLabel}
              </button>
              <button
                type="button"
                className={`chip-btn ${audienceMode === 'hydrologist' ? 'chip-btn--active' : ''}`}
                aria-pressed={audienceMode === 'hydrologist'}
                onClick={() => onAudienceModeChange('hydrologist')}
              >
                <Eye size={14} aria-hidden="true" />
                {t.hydrologistModeLabel}
              </button>
            </div>

            <button
              type="button"
              className={`chip-btn ${largeText ? 'chip-btn--active' : ''}`}
              aria-pressed={largeText}
              onClick={onToggleLargeText}
            >
              <Type size={14} aria-hidden="true" />
              {t.largeTextLabel}
            </button>
            <button
              type="button"
              className={`chip-btn ${highContrast ? 'chip-btn--active' : ''}`}
              aria-pressed={highContrast}
              onClick={onToggleHighContrast}
            >
              <Contrast size={14} aria-hidden="true" />
              {t.highContrastLabel}
            </button>

            <div className="lang-box-inline">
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
        </div>
      </nav>

      <div className="page-shell" style={{ paddingBottom: 0, flex: 'none' }}>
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
      </div>
    </>
  );
}
