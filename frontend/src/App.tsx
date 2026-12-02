import { useCallback, useEffect, useState } from 'react';
import { fetchCases, fetchHealth, scoreReliabilityCase } from './api/client';
import { ExpertDetails } from './components/ExpertDetails';
import { FarmerHeader } from './components/FarmerHeader';
import { FarmerResultCard } from './components/FarmerResultCard';
import { LocationCaseBar } from './components/LocationCaseBar';
import { ScientificView } from './components/ScientificView';
import {
  BackendErrorAlert,
  EmptyCasesAlert,
  LoadingCard,
} from './components/StateFeedback';
import {
  resolveInitialLanguage,
  TRANSLATIONS,
  type LanguageCode,
} from './i18n/translations';
import type { HealthResponse, ReliabilityResponse } from './types/reliability';

type AppView = 'farmer' | 'scientific';

function resolveInitialView(): AppView {
  if (typeof window === 'undefined') {
    return 'farmer';
  }
  const param = new URLSearchParams(window.location.search).get('view');
  return param === 'scientific' ? 'scientific' : 'farmer';
}

export function App() {
  const [view, setView] = useState<AppView>(() => resolveInitialView());
  const [language, setLanguage] = useState<LanguageCode>(() => resolveInitialLanguage());
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<string[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string>('demo-001');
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
      setSelectedCaseId(targetId);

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

  const switchView = useCallback((nextView: AppView) => {
    setView(nextView);
    if (typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }, []);

  return (
    <div className={view === 'scientific' ? 'page-shell page-shell--wide' : 'page-shell'}>
      <FarmerHeader
        health={health}
        language={language}
        onLanguageChange={setLanguage}
        t={t}
      />

      <main style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {view === 'scientific' ? (
          <ScientificView
            health={health}
            cases={cases}
            selectedCaseId={selectedCaseId}
            onCaseChange={(id) => {
              setSelectedCaseId(id);
              void runCheck(id);
            }}
            onRefreshBackend={() => void runCheck(selectedCaseId)}
            loading={loading}
            error={error}
            response={response}
            onBackToFarmer={() => switchView('farmer')}
          />
        ) : (
          <>
            <LocationCaseBar
              cases={cases}
              selectedCaseId={selectedCaseId}
              onCaseChange={(id) => {
                setSelectedCaseId(id);
                void runCheck(id);
              }}
              onCheck={() => void runCheck(selectedCaseId)}
              loading={loading}
              t={t}
            />

            {error && (
              <BackendErrorAlert
                message={error}
                onRetry={() => void runCheck(selectedCaseId)}
                t={t}
              />
            )}

            {emptyCases && !loading && !error && (
              <EmptyCasesAlert onRetry={() => void runCheck(selectedCaseId)} t={t} />
            )}

            {loading && <LoadingCard text={t.loadingText} />}

            {!loading && !error && response && (
              <>
                <FarmerResultCard response={response} t={t} />
                <ExpertDetails response={response} summaryLabel={t.expertSummary} />
              </>
            )}
          </>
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
            onClick={() => switchView(view === 'farmer' ? 'scientific' : 'farmer')}
          >
            {view === 'farmer' ? 'Scientific Version' : 'Farmer View'}
          </button>
        </div>
      </footer>
    </div>
  );
}

export default App;
