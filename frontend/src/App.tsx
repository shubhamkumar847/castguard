import { useCallback, useEffect, useState } from 'react';
import { fetchCases, fetchHealth, scoreReliabilityCase } from './api/client';
import { AppHeader } from './components/AppHeader';
import { ScientificView } from './components/ScientificView';
import { ScreenCaseHistory } from './components/ScreenCaseHistory';
import { ScreenDashboard, VERIFIED_SMOKE_OPTION_ID } from './components/ScreenDashboard';
import { ScreenKishan } from './components/ScreenKishan';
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

function resolveInitialKishanMode(): boolean {
  if (typeof window === 'undefined') {
    return false;
  }
  return new URLSearchParams(window.location.search).get('mode')?.trim().toLowerCase() === 'kishan';
}

export function App() {
  const [activeScreen, setActiveScreen] = useState<AppScreen>(() => resolveInitialScreen());
  const [kishanMode, setKishanMode] = useState<boolean>(() => resolveInitialKishanMode());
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
  const [utcClock, setUtcClock] = useState<string>('--:--:--');
  const [istClock, setIstClock] = useState<string>('--:--');

  const t = TRANSLATIONS[language];

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  useEffect(() => {
    document.documentElement.classList.toggle('theme-large-text', largeText);
    return () => document.documentElement.classList.remove('theme-large-text');
  }, [largeText]);

  useEffect(() => {
    document.documentElement.classList.toggle('theme-high-contrast', highContrast);
    return () => document.documentElement.classList.remove('theme-high-contrast');
  }, [highContrast]);

  useEffect(() => {
    const updateClocks = () => {
      const now = new Date();
      setUtcClock(now.toISOString().slice(11, 19));
      setIstClock(
        now.toLocaleTimeString('en-GB', {
          timeZone: 'Asia/Kolkata',
          hour: '2-digit',
          minute: '2-digit',
          hour12: false,
        }),
      );
    };
    updateClocks();
    const timer = window.setInterval(updateClocks, 10000);
    return () => window.clearInterval(timer);
  }, []);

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
    setKishanMode(false);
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

  return (
    <div className="app-root">
      <AppHeader
        health={health}
        utcClock={utcClock}
        istClock={istClock}
        language={language}
        onLanguageChange={setLanguage}
        activeScreen={activeScreen}
        onScreenChange={switchScreen}
        kishanMode={kishanMode}
        onToggleKishanMode={() => setKishanMode((v) => !v)}
        largeText={largeText}
        onToggleLargeText={() => setLargeText((v) => !v)}
        highContrast={highContrast}
        onToggleHighContrast={() => setHighContrast((v) => !v)}
        t={t}
      />

      <main className="page-shell">
        {kishanMode ? (
          <ScreenKishan
            health={health}
            cases={cases}
            selectedRecordId={selectedRecordId}
            onSelectRecord={handleSelectRecord}
            onRefresh={handleRefresh}
            loading={loading}
            error={error}
            emptyCases={emptyCases}
            response={response}
            onExitKishanMode={() => setKishanMode(false)}
            t={t}
          />
        ) : (
          <>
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
                t={t}
              />
            )}

            {activeScreen === 'history' && (
              <ScreenCaseHistory cases={cases} activeResponse={response} health={health} />
            )}

            {activeScreen === 'provenance' && <ScreenProvenance activeResponse={response} />}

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
          </>
        )}
      </main>

      <footer className="veyra-footer" role="contentinfo">
        <div className="veyra-footer-inner">
          <div>
            <strong>CASTGUARD</strong> synthetic replay prototype · Advisory only · Branch:{' '}
            <code>feature/aditya-frontend-ui</code>
            {!kishanMode && (
              <div className="footer-meta-row" style={{ marginTop: '4px' }}>
                <span>
                  Model: <strong>deterministic_safety_demo (NOT_A_TRAINED_MODEL)</strong>
                </span>
                <span>
                  Archive: <strong>dataset_v1 (1,220 clean days)</strong>
                </span>
                <span>
                  Threshold: <strong>OPEN_UNSET (ABSTAIN)</strong>
                </span>
              </div>
            )}
          </div>

          <button
            type="button"
            className="footer-version-link"
            onClick={() => switchScreen(activeScreen === 'research' && !kishanMode ? 'dashboard' : 'research')}
          >
            {activeScreen === 'research' && !kishanMode ? 'Back to Dashboard' : 'Scientific Version'}
          </button>
        </div>
      </footer>
    </div>
  );
}

export default App;
