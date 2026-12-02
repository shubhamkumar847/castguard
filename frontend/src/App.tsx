import { useCallback, useEffect, useState } from 'react';
import { fetchCases, fetchHealth, scoreReliabilityCase } from './api/client';
import { AppHeader } from './components/AppHeader';
import { ScientificView } from './components/ScientificView';
import { ScreenCaseHistory } from './components/ScreenCaseHistory';
import { ScreenDashboard, VERIFIED_SMOKE_OPTION_ID } from './components/ScreenDashboard';
import { ScreenMethodology } from './components/ScreenMethodology';
import { ScreenProvenance } from './components/ScreenProvenance';
import {
  resolveInitialLanguage,
  TRANSLATIONS,
  type LanguageCode,
} from './i18n/translations';
import type {
  AppScreen,
  HealthResponse,
  ReliabilityResponse,
  UserAudienceMode,
} from './types/reliability';

function resolveInitialScreen(): AppScreen {
  if (typeof window === 'undefined') {
    return 'dashboard';
  }
  const params = new URLSearchParams(window.location.search);
  if (params.get('view') === 'scientific') {
    return 'research';
  }
  const screen = params.get('screen')?.trim().toLowerCase();
  if (
    screen === 'dashboard' ||
    screen === 'history' ||
    screen === 'provenance' ||
    screen === 'methodology' ||
    screen === 'research'
  ) {
    return screen;
  }
  return 'dashboard';
}

export function App() {
  const [activeScreen, setActiveScreen] = useState<AppScreen>(() => resolveInitialScreen());
  const [audienceMode, setAudienceMode] = useState<UserAudienceMode>('officer');
  const [largeText, setLargeText] = useState<boolean>(false);
  const [highContrast, setHighContrast] = useState<boolean>(false);
  const [language, setLanguage] = useState<LanguageCode>(() => resolveInitialLanguage());
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<string[]>([]);
  const [selectedReplayId, setSelectedReplayId] = useState<string>('demo-001');
  const [selectedRecordId, setSelectedRecordId] = useState<string>('demo-001');
  const [response, setResponse] = useState<ReliabilityResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [emptyCases, setEmptyCases] = useState<boolean>(false);

  const t = TRANSLATIONS[language];

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  const runCheck = useCallback(async (caseIdToScore?: string) => {
    setLoading(true);
    setError(null);
    setEmptyCases(false);

    try {
      const [healthData, casesData] = await Promise.all([fetchHealth(), fetchCases()]);
      setHealth(healthData);

      if (!casesData.cases || casesData.cases.length === 0) {
        setCases([]);
        setResponse(null);
        setEmptyCases(true);
        return;
      }

      setCases(casesData.cases);
      const targetId =
        caseIdToScore && casesData.cases.includes(caseIdToScore)
          ? caseIdToScore
          : casesData.cases[0];
      setSelectedReplayId(targetId);
      setSelectedRecordId(targetId);

      const scored = await scoreReliabilityCase(targetId);
      setResponse(scored);
    } catch (err) {
      setResponse(null);
      setError(
        err instanceof Error ? err.message : 'Unable to connect to CASTGUARD backend.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void runCheck('demo-001');
  }, [runCheck]);

  const switchScreen = useCallback((screen: AppScreen) => {
    setActiveScreen(screen);
    if (typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }, []);

  const handleSelectRecord = (recordId: string) => {
    setSelectedRecordId(recordId);
    if (recordId !== VERIFIED_SMOKE_OPTION_ID) {
      setSelectedReplayId(recordId);
      void runCheck(recordId);
    }
  };

  const handleRefresh = () => {
    if (selectedRecordId === VERIFIED_SMOKE_OPTION_ID) {
      setSelectedRecordId(selectedReplayId);
      void runCheck(selectedReplayId);
    } else {
      void runCheck(selectedReplayId);
    }
  };

  const shellClasses = [
    'page-shell',
    activeScreen !== 'dashboard' || audienceMode === 'hydrologist' ? 'page-shell--wide' : '',
    largeText ? 'theme-large-text' : '',
    highContrast ? 'theme-high-contrast' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className={shellClasses}>
      <AppHeader
        health={health}
        language={language}
        onLanguageChange={setLanguage}
        activeScreen={activeScreen}
        onScreenChange={switchScreen}
        audienceMode={audienceMode}
        onAudienceModeChange={setAudienceMode}
        largeText={largeText}
        onToggleLargeText={() => setLargeText((v) => !v)}
        highContrast={highContrast}
        onToggleHighContrast={() => setHighContrast((v) => !v)}
        t={t}
      />

      <main style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {activeScreen === 'dashboard' && (
          <ScreenDashboard
            health={health}
            cases={cases}
            selectedRecordId={selectedRecordId}
            onSelectRecord={handleSelectRecord}
            onRefresh={handleRefresh}
            loading={loading}
            error={error}
            emptyCases={emptyCases}
            response={response}
            audienceMode={audienceMode}
            t={t}
          />
        )}

        {activeScreen === 'history' && (
          <ScreenCaseHistory cases={cases} activeResponse={response} health={health} />
        )}

        {activeScreen === 'provenance' && (
          <ScreenProvenance activeResponse={response} audienceMode={audienceMode} />
        )}

        {activeScreen === 'methodology' && <ScreenMethodology />}

        {activeScreen === 'research' && (
          <ScientificView
            health={health}
            cases={cases}
            selectedCaseId={selectedReplayId}
            onCaseChange={(id) => {
              setSelectedReplayId(id);
              void runCheck(id);
            }}
            onRefreshBackend={() => void runCheck(selectedReplayId)}
            loading={loading}
            error={error}
            response={response}
            onBackToFarmer={() => switchScreen('dashboard')}
          />
        )}
      </main>

      <footer className="footer-note">
        <div>
          CASTGUARD synthetic replay prototype · Advisory only · Branch: feature/aditya-frontend-ui
        </div>
        <div className="footer-actions">
          <button
            type="button"
            className="footer-version-link"
            onClick={() => switchScreen(activeScreen === 'research' ? 'dashboard' : 'research')}
          >
            {activeScreen === 'research' ? 'Back to Dashboard' : 'Scientific Version'}
          </button>
        </div>
      </footer>
    </div>
  );
}

export default App;
