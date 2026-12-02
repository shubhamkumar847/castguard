import { useCallback, useEffect, useMemo, useState } from 'react';
import { Shield } from 'lucide-react';
import { fetchCases, fetchHealth, scoreReliabilityCase } from './api/client';
import { AdvisoryBanner } from './components/AdvisoryBanner';
import { BasinMap } from './components/BasinMap';
import { CaseComparisonTable, type AssessmentItem } from './components/CaseComparisonTable';
import { ChartsPanel } from './components/ChartsPanel';
import { EvidencePanel } from './components/EvidencePanel';
import { FilterToolbar } from './components/FilterToolbar';
import { OverviewBar } from './components/OverviewBar';
import { ProvenancePanel } from './components/ProvenancePanel';
import { ReliabilityCard } from './components/ReliabilityCard';
import {
  BackendErrorAlert,
  EmptyFilterState,
  LoadingDashboardSkeleton,
  StaleDataBanner,
} from './components/StateFeedback';
import { MOCKED_PREVIEW_SCENARIOS } from './data/previewScenarios';
import type { DataOrigin, FilterState, HealthResponse } from './types/reliability';
import { computeLeadHours, extractFixtureType } from './utils/formatters';

const DEFAULT_FILTERS: FilterState = {
  variable: 'ALL',
  provider: 'ALL',
  product: 'ALL',
  leadHours: 'ALL',
  state: 'ALL',
};

export function App() {
  const isFileOrigin =
    typeof window !== 'undefined' && window.location.protocol === 'file:';
  const wantsPreview =
    typeof window !== 'undefined' &&
    new URLSearchParams(window.location.search).get('mode') === 'preview';
  const [origin, setOrigin] = useState<DataOrigin>(
    isFileOrigin || wantsPreview ? 'MOCKED_UI_PREVIEW' : 'SYNTHETIC_REPLAY_LIVE_API',
  );
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cases, setCases] = useState<string[]>(['demo-001']);
  const [selectedCaseId, setSelectedCaseId] = useState<string>('demo-001');
  const [selectedPreviewId, setSelectedPreviewId] = useState<string>(
    MOCKED_PREVIEW_SCENARIOS[0].id,
  );
  const [liveItems, setLiveItems] = useState<AssessmentItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS);

  const loadLiveReplay = useCallback(async (preferredCaseId?: string) => {
    setLoading(true);
    setBackendError(null);
    try {
      const [healthData, casesData] = await Promise.all([fetchHealth(), fetchCases()]);
      const caseList = casesData.cases.length > 0 ? casesData.cases : ['demo-001'];
      const scoredResponses = await Promise.all(
        caseList.map((id) => scoreReliabilityCase(id)),
      );

      const items: AssessmentItem[] = scoredResponses.map((resp) => ({
        id: resp.case_id,
        provider: String(resp.provenance[0]?.provider ?? 'DEMO_FIXTURE'),
        product: String(resp.provenance[0]?.product ?? 'SYNTHETIC_NWP'),
        forecastValue: 'Synthetic replay fixture',
        isStale: resp.reason_codes.includes('STALE_DATA_WARNING'),
        response: resp,
      }));

      setHealth(healthData);
      setCases(caseList);
      setLiveItems(items);
      if (preferredCaseId && caseList.includes(preferredCaseId)) {
        setSelectedCaseId(preferredCaseId);
      } else if (caseList.length > 0) {
        setSelectedCaseId(caseList[0]);
      }
    } catch (err) {
      setHealth(null);
      setLiveItems([]);
      setBackendError(
        err instanceof Error ? err.message : 'Unable to reach CASTGUARD replay API.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (origin === 'SYNTHETIC_REPLAY_LIVE_API') {
      void loadLiveReplay(selectedCaseId);
    } else {
      setLoading(false);
      setBackendError(null);
    }
  }, [origin, loadLiveReplay]);

  const previewItems = useMemo<AssessmentItem[]>(
    () =>
      MOCKED_PREVIEW_SCENARIOS.map((scenario) => ({
        id: scenario.id,
        provider: scenario.provider,
        product: scenario.product,
        forecastValue: scenario.forecastValue,
        isStale: Boolean(scenario.isStale),
        response: scenario.response,
      })),
    [],
  );

  const allItems = origin === 'MOCKED_UI_PREVIEW' ? previewItems : liveItems;

  const filteredItems = useMemo(
    () =>
      allItems.filter((item) => {
        if (filters.state !== 'ALL' && item.response.state !== filters.state) return false;
        if (filters.variable !== 'ALL' && item.response.variable !== filters.variable) return false;
        if (filters.provider !== 'ALL' && item.provider !== filters.provider) return false;
        if (filters.product !== 'ALL' && item.product !== filters.product) return false;
        if (filters.leadHours !== 'ALL') {
          const lead = computeLeadHours(item.response.issue_time, item.response.valid_time);
          if (lead !== Number(filters.leadHours)) return false;
        }
        return true;
      }),
    [allItems, filters],
  );

  const selectedId = origin === 'MOCKED_UI_PREVIEW' ? selectedPreviewId : selectedCaseId;
  const activeItem =
    filteredItems.find((item) => item.id === selectedId) ?? filteredItems[0] ?? null;

  const activeResponse = activeItem?.response ?? null;
  const providerLabel = activeItem?.provider ?? 'DEMO_FIXTURE';
  const productLabel = activeItem?.product ?? 'SYNTHETIC_NWP';
  const forecastValueLabel = activeItem?.forecastValue ?? 'Synthetic replay fixture';
  const isStale = Boolean(
    activeItem?.isStale || activeResponse?.reason_codes.includes('STALE_DATA_WARNING'),
  );

  const availableVariables = useMemo(
    () => Array.from(new Set(allItems.map((i) => i.response.variable))),
    [allItems],
  );
  const availableProviders = useMemo(
    () => Array.from(new Set(allItems.map((i) => i.provider))),
    [allItems],
  );
  const availableProducts = useMemo(
    () => Array.from(new Set(allItems.map((i) => i.product))),
    [allItems],
  );

  const handleSelectItem = useCallback(
    (id: string) => {
      if (origin === 'MOCKED_UI_PREVIEW') {
        setSelectedPreviewId(id);
      } else {
        setSelectedCaseId(id);
      }
    },
    [origin],
  );

  const fixtureType = activeResponse ? extractFixtureType(activeResponse) : 'SYNTHETIC_REPLAY_ONLY';

  return (
    <div className="app-shell">
      <AdvisoryBanner origin={origin} fixtureType={fixtureType} health={health} />

      <header className="header-bar">
        <div className="brand-lockup">
          <span className="brand-lockup__eyebrow">Team HexArk · Forecast Reliability Intelligence</span>
          <h1>
            <Shield size={24} color="#38bdf8" aria-hidden="true" />
            CASTGUARD Operations Console
          </h1>
          <p className="brand-lockup__sub">
            Decision-support reliability layer evaluating when NWP guidance warrants extra scrutiny.
          </p>
        </div>
      </header>

      <OverviewBar
        response={activeResponse}
        health={health}
        backendError={backendError}
        origin={origin}
        isStale={isStale}
      />

      <FilterToolbar
        origin={origin}
        onOriginChange={(nextOrigin) => {
          setFilters(DEFAULT_FILTERS);
          setOrigin(nextOrigin);
        }}
        cases={cases}
        selectedCaseId={selectedCaseId}
        onCaseChange={(caseId) => {
          setSelectedCaseId(caseId);
        }}
        previewScenarios={MOCKED_PREVIEW_SCENARIOS}
        selectedPreviewId={selectedPreviewId}
        onPreviewChange={setSelectedPreviewId}
        filters={filters}
        onFilterChange={setFilters}
        availableVariables={availableVariables}
        availableProviders={availableProviders}
        availableProducts={availableProducts}
        onRefresh={() => {
          if (origin === 'SYNTHETIC_REPLAY_LIVE_API') {
            void loadLiveReplay(selectedCaseId);
          }
        }}
        loading={loading}
      />

      {origin === 'SYNTHETIC_REPLAY_LIVE_API' && backendError && (
        <BackendErrorAlert
          message={backendError}
          onRetry={() => void loadLiveReplay(selectedCaseId)}
          onSwitchToPreview={() => setOrigin('MOCKED_UI_PREVIEW')}
        />
      )}

      {isStale && activeResponse && <StaleDataBanner issueTime={activeResponse.issue_time} />}

      {loading ? (
        <LoadingDashboardSkeleton />
      ) : allItems.length === 0 ? null : !activeItem || !activeResponse ? (
        <EmptyFilterState onReset={() => setFilters(DEFAULT_FILTERS)} />
      ) : (
        <main style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <section className="dashboard-grid">
            <ReliabilityCard
              response={activeResponse}
              providerLabel={providerLabel}
              productLabel={productLabel}
              forecastValueLabel={forecastValueLabel}
            />
            <BasinMap
              response={activeResponse}
              allResponses={filteredItems.map((i) => i.response)}
              onSelectCase={(caseId) => {
                const match = filteredItems.find((i) => i.response.case_id === caseId);
                if (match) handleSelectItem(match.id);
              }}
            />
          </section>

          <CaseComparisonTable
            items={filteredItems}
            totalCount={allItems.length}
            selectedId={activeItem.id}
            onSelect={handleSelectItem}
          />

          <section className="dashboard-grid">
            <EvidencePanel response={activeResponse} />
            <ProvenancePanel response={activeResponse} />
          </section>

          <ChartsPanel response={activeResponse} />
        </main>
      )}

      <footer className="footer-disclaimer">
        <span>
          CASTGUARD complements official forecasts and hydrological warnings. Future verification
          is used solely for post-hoc evaluation and never enters t0 scoring.
        </span>
        <span className="mono">Branch: feature/aditya-frontend-ui · Owner: Aditya (P4)</span>
      </footer>
    </div>
  );
}

export default App;
