import { useCallback, useEffect, useMemo, useState } from 'react';
import { ArrowDown, Shield } from 'lucide-react';
import { fetchCases, fetchHealth, scoreReliabilityCase } from './api/client';
import { AdvisoryBanner } from './components/AdvisoryBanner';
import { BasinMap } from './components/BasinMap';
import { CaseComparisonTable, type AssessmentItem } from './components/CaseComparisonTable';
import { ChartsPanel } from './components/ChartsPanel';
import { EvidencePanel } from './components/EvidencePanel';
import { FilterToolbar } from './components/FilterToolbar';
import { HeroStudy } from './components/HeroStudy';
import { OverviewBar } from './components/OverviewBar';
import { ProvenancePanel } from './components/ProvenancePanel';
import { ReliabilityCard } from './components/ReliabilityCard';
import { ResearchSections } from './components/ResearchSections';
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

const CHAPTER_LINKS: Array<[string, string, string]> = [
  ['overview', '00', 'Project overview'],
  ['data', '01', 'Data workspace'],
  ['method', '02', 'Model specification'],
  ['evaluation', '03', 'Evaluation'],
  ['sources', '04', 'Sources'],
];

function useActiveChapter(): string {
  const [chapter, setChapter] = useState('overview');

  useEffect(() => {
    let raf = 0;
    const update = () => {
      raf = 0;
      let current = 'overview';
      const threshold = typeof window !== 'undefined' ? window.innerHeight * 0.35 : 300;
      for (const [id] of CHAPTER_LINKS) {
        const el = document.getElementById(id);
        if (el && el.getBoundingClientRect().top < threshold) {
          current = id;
        }
      }
      setChapter(current);
    };

    const onScroll = () => {
      if (!raf) raf = window.requestAnimationFrame(update);
    };

    window.addEventListener('scroll', onScroll, { passive: true });
    update();
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.cancelAnimationFrame(raf);
    };
  }, []);

  return chapter;
}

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
  const activeChapter = useActiveChapter();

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
    <div>
      <header className="site-header">
        <a className="site-brand" href="#overview">
          <Shield size={18} aria-hidden="true" />
          Castguard <span className="brand-index">/ RESEARCH</span>
        </a>
        <span className="header-description">
          An investigation into forecast reliability · Team HexArk
        </span>
        <div className="header-actions">
          <a className="header-link" href="#data">
            Explore the data <ArrowDown size={13} aria-hidden="true" />
          </a>
        </div>
      </header>

      <nav
        className={`chapter-rail ${activeChapter === 'data' ? 'on-blue' : ''}`}
        aria-label="Research chapters"
      >
        {CHAPTER_LINKS.map(([id, num, label]) => (
          <a
            key={id}
            href={`#${id}`}
            className={activeChapter === id ? 'active' : undefined}
            aria-label={`${num}: ${label}`}
          >
            {num}
          </a>
        ))}
      </nav>

      <main>
        <HeroStudy
          issueTime={activeResponse?.issue_time}
          lat={activeResponse?.location.lat}
          lon={activeResponse?.location.lon}
        />

        <section className="data-lab chapter" id="data" aria-label="CASTGUARD Operations Console">
          <div className="lab-topline">
            <span>01 / THE DATA WORKSPACE</span>
            <span className="lab-mode-dot">
              <i />
              {origin === 'MOCKED_UI_PREVIEW' ? 'MOCKED UI PREVIEW MODE' : 'SYNTHETIC REPLAY API'}
            </span>
          </div>

          <AdvisoryBanner origin={origin} fixtureType={fixtureType} health={health} />

          <div className="lab-title-row">
            <div>
              <h1>
                The evidence.
                <br />
                <span>In full resolution.</span>
              </h1>
              <p className="lab-title-sub">
                CASTGUARD Operations Console — Forecast Reliability Intelligence
              </p>
            </div>
            <div className="lab-title-aside">
              Inspect issue-time inputs, review calibrated or demo reliability states, and verify
              every reason code back to source provenance.
              <br />
              <a href="#response">FULL DATA RECORD ↓</a>
            </div>
          </div>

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
            onCaseChange={(caseId) => setSelectedCaseId(caseId)}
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
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <section className="dashboard-grid">
                <ReliabilityCard
                  response={activeResponse}
                  providerLabel={providerLabel}
                  productLabel={productLabel}
                  forecastValueLabel={forecastValueLabel}
                />
                <EvidencePanel response={activeResponse} />
              </section>

              <BasinMap
                response={activeResponse}
                allResponses={filteredItems.map((i) => i.response)}
                onSelectCase={(caseId) => {
                  const match = filteredItems.find((i) => i.response.case_id === caseId);
                  if (match) handleSelectItem(match.id);
                }}
              />

              <CaseComparisonTable
                items={filteredItems}
                totalCount={allItems.length}
                selectedId={activeItem.id}
                onSelect={handleSelectItem}
              />

              <ChartsPanel response={activeResponse} />
            </div>
          )}
        </section>

        {activeResponse && <ProvenancePanel response={activeResponse} />}

        <ResearchSections />
      </main>
    </div>
  );
}

export default App;
