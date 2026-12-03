import { useCallback, useEffect, useState } from 'react';
import {
  fetchCases,
  fetchContractMetadata,
  fetchDataMlStatus,
  fetchHealth,
  fetchReadiness,
  scoreAreaErrorV21,
  scoreInlineForecast,
  scoreReliabilityCase,
  scoreSyntheticPreview,
} from './api/client';
import { AppHeader } from './components/AppHeader';
import { ScientificView } from './components/ScientificView';
import { ScreenCaseHistory } from './components/ScreenCaseHistory';
import {
  AREA_BASIN_OPTION_PREFIX,
  CUSTOM_GEFS_OPTION_ID,
  ScreenDashboard,
  VERIFIED_SMOKE_OPTION_ID,
} from './components/ScreenDashboard';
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
  AreaErrorV21Response,
  ContractMetadataResponse,
  DataMlStatusResponse,
  HealthResponse,
  InlineForecastInput,
  ReadinessResponse,
  ReliabilityResponse,
} from './types/reliability';

const DEFAULT_INLINE_FORECAST: InlineForecastInput = {
  product: 'GEFSv12_reforecast',
  issue_time_utc: '2019-07-10T00:00:00Z',
  lead_day: 1,
  lat: 26.5,
  lon: 88.75,
  feature_available_utc: '2019-07-10T00:00:00Z',
  member_precip_mm: {
    c00: 42.39,
    p01: 38.1,
    p02: 47.2,
    p03: 40.5,
    p04: 44.0,
  },
  extra_metadata_keys: [],
};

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
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [contractMetadata, setContractMetadata] = useState<ContractMetadataResponse | null>(null);
  const [dataMlStatus, setDataMlStatus] = useState<DataMlStatusResponse | null>(null);
  const [syntheticPreview, setSyntheticPreview] = useState<ReliabilityResponse | null>(null);
  const [areaV21Result, setAreaV21Result] = useState<AreaErrorV21Response | null>(null);
  const [mlProbeLoading, setMlProbeLoading] = useState<boolean>(false);
  const [mlProbeError, setMlProbeError] = useState<string | null>(null);
  const [cases, setCases] = useState<string[]>([]);
  const [selectedReplayId, setSelectedReplayId] = useState<string>('CASE-TEESTA-DEMO-001');
  const [selectedRecordId, setSelectedRecordId] = useState<string>('CASE-TEESTA-DEMO-001');
  const [inlineInput, setInlineInput] = useState<InlineForecastInput>(DEFAULT_INLINE_FORECAST);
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

  const syncTelemetry = useCallback(async () => {
    const [healthData, casesData] = await Promise.all([fetchHealth(), fetchCases()]);
    setHealth(healthData);
    const [rdRes, metaRes, mlStatusRes] = await Promise.allSettled([
      fetchReadiness(),
      fetchContractMetadata(),
      fetchDataMlStatus(),
    ]);
    if (rdRes.status === 'fulfilled') setReadiness(rdRes.value);
    if (metaRes.status === 'fulfilled') setContractMetadata(metaRes.value);
    if (mlStatusRes.status === 'fulfilled') setDataMlStatus(mlStatusRes.value);
    return { healthData, casesData };
  }, []);

  const runCheck = useCallback(
    async (caseIdToScore?: string) => {
      setLoading(true);
      setError(null);
      setEmptyCases(false);

      try {
        const { casesData } = await syncTelemetry();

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
        setSelectedRecordId((prev) =>
          prev === CUSTOM_GEFS_OPTION_ID ? prev : targetId,
        );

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
    },
    [syncTelemetry],
  );

  const runInlineCheck = useCallback(
    async (payload: InlineForecastInput) => {
      setLoading(true);
      setError(null);
      setEmptyCases(false);
      try {
        const [scored] = await Promise.all([
          scoreInlineForecast(payload),
          syncTelemetry().catch(() => null),
        ]);
        setResponse(scored);
      } catch (err) {
        setResponse(null);
        setError(
          err instanceof Error ? err.message : 'Failed scoring GEFSv12 forecast inputs.',
        );
      } finally {
        setLoading(false);
      }
    },
    [syncTelemetry],
  );

  useEffect(() => {
    void runCheck();
  }, [runCheck]);

  const build25BasinRecords = useCallback(
    (statusData: DataMlStatusResponse | null) => {
      const subbasins = statusData?.data_layer.area_v2_subbasins ?? [];
      const fallbackIds = subbasins.length > 0 ? subbasins.map((s) => s.area_id) : ['hybas_l7_4070912240'];
      const recordsByArea: Record<string, Record<string, unknown>> = {};
      for (const areaId of fallbackIds) {
        recordsByArea[areaId] = {
          area_id: areaId,
          valid_month: 7,
          valid_day_of_year: 191,
          forecast_mm: 42.39,
          fcst_0_3h_mm: 3.39,
          fcst_3_6h_mm: 4.24,
          fcst_6_12h_mm: 10.6,
          fcst_12_18h_mm: 12.72,
          fcst_18_24h_mm: 10.6,
          fcst_24_27h_mm: 4.23,
          fcst_cell_max_mm: 59.85,
          fcst_cell_std_mm: 10.6,
        };
      }
      return recordsByArea;
    },
    [],
  );

  const runMlLayerChecks = useCallback(async () => {
    setMlProbeLoading(true);
    setMlProbeError(null);
    try {
      const statusData = await fetchDataMlStatus();
      setDataMlStatus(statusData);
      const recordsByArea = build25BasinRecords(statusData);

      const [synthRes, v21Res] = await Promise.all([
        scoreSyntheticPreview(inlineInput),
        scoreAreaErrorV21(recordsByArea),
      ]);
      setSyntheticPreview(synthRes);
      setAreaV21Result(v21Res);
    } catch (err) {
      setMlProbeError(err instanceof Error ? err.message : 'Failed probing backend ML endpoints.');
    } finally {
      setMlProbeLoading(false);
    }
  }, [build25BasinRecords, inlineInput]);

  const runAreaBasinCheck = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const statusData = dataMlStatus ?? (await fetchDataMlStatus());
      if (!dataMlStatus) {
        setDataMlStatus(statusData);
      }
      const v21Res = await scoreAreaErrorV21(build25BasinRecords(statusData));
      setAreaV21Result(v21Res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed scoring 25-sub-basin Area v2.1 check.',
      );
    } finally {
      setLoading(false);
    }
  }, [build25BasinRecords, dataMlStatus]);

  const switchScreen = useCallback((screen: AppScreen) => {
    setKishanMode(false);
    setActiveScreen(screen);
    if (typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }, []);

  const handleSelectRecord = (recordId: string) => {
    setSelectedRecordId(recordId);
    if (recordId === VERIFIED_SMOKE_OPTION_ID) {
      return;
    }
    if (recordId === CUSTOM_GEFS_OPTION_ID) {
      void runInlineCheck(inlineInput);
      return;
    }
    if (recordId.startsWith(AREA_BASIN_OPTION_PREFIX)) {
      void runAreaBasinCheck();
      return;
    }
    setSelectedReplayId(recordId);
    void runCheck(recordId);
  };

  const handleRefresh = () => {
    if (selectedRecordId === VERIFIED_SMOKE_OPTION_ID) {
      setSelectedRecordId(selectedReplayId);
      void runCheck(selectedReplayId);
    } else if (selectedRecordId === CUSTOM_GEFS_OPTION_ID) {
      void runInlineCheck(inlineInput);
    } else if (selectedRecordId.startsWith(AREA_BASIN_OPTION_PREFIX)) {
      void runAreaBasinCheck();
    } else {
      void runCheck(selectedReplayId);
    }
  };

  return (
    <div className="app-root">
      <AppHeader
        health={health}
        readiness={readiness}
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
            readiness={readiness}
            dataMlStatus={dataMlStatus}
            areaV21Result={areaV21Result}
            cases={cases}
            selectedRecordId={selectedRecordId}
            onSelectRecord={handleSelectRecord}
            inlineInput={inlineInput}
            onInlineInputChange={setInlineInput}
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
                readiness={readiness}
                dataMlStatus={dataMlStatus}
                areaV21Result={areaV21Result}
                cases={cases}
                selectedRecordId={selectedRecordId}
                onSelectRecord={handleSelectRecord}
                inlineInput={inlineInput}
                onInlineInputChange={setInlineInput}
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

            {activeScreen === 'provenance' && (
              <ScreenProvenance
                activeResponse={response}
                readiness={readiness}
                contractMetadata={contractMetadata}
              />
            )}

            {activeScreen === 'methodology' && <ScreenMethodology />}

            {activeScreen === 'research' && (
              <ScientificView
                health={health}
                readiness={readiness}
                contractMetadata={contractMetadata}
                dataMlStatus={dataMlStatus}
                syntheticPreview={syntheticPreview}
                areaV21Result={areaV21Result}
                mlProbeLoading={mlProbeLoading}
                mlProbeError={mlProbeError}
                onRunMlLayerChecks={() => void runMlLayerChecks()}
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
                  Backend: <strong>FastAPI ({readiness?.fallback_mode ?? 'FAIL_CLOSED_ABSTAIN'})</strong>
                </span>
                <span>
                  Archive: <strong>dataset_v1 (1,220 clean days)</strong>
                </span>
                <span>
                  Gates: <strong>C4/C5 OPEN (ABSTAIN)</strong>
                </span>
              </div>
            )}
          </div>

          <button
            type="button"
            className="footer-version-link"
            onClick={() =>
              switchScreen(activeScreen === 'research' && !kishanMode ? 'dashboard' : 'research')
            }
          >
            {activeScreen === 'research' && !kishanMode ? 'Back to Dashboard' : 'Scientific Version'}
          </button>
        </div>
      </footer>
    </div>
  );
}

export default App;
