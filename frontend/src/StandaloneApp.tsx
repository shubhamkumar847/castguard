import { useMemo, useState } from 'react';
import { Shield, SlidersHorizontal } from 'lucide-react';
import { AdvisoryBanner } from './components/AdvisoryBanner';
import { BasinMap } from './components/BasinMap';
import { ChartsPanel } from './components/ChartsPanel';
import { EvidencePanel } from './components/EvidencePanel';
import { OverviewBar } from './components/OverviewBar';
import { ProvenancePanel } from './components/ProvenancePanel';
import { ReliabilityCard } from './components/ReliabilityCard';
import { EmptyFilterState, StaleDataBanner } from './components/StateFeedback';
import { MOCKED_PREVIEW_SCENARIOS } from './data/previewScenarios';
import type {
  FilterState,
  HealthResponse,
  ReliabilityResponse,
  ReliabilityState,
} from './types/reliability';
import { computeLeadHours } from './utils/formatters';

interface SimulatorInputs {
  caseId: string;
  variable: string;
  provider: string;
  product: string;
  forecastValue: string;
  lat: number;
  lon: number;
  leadHours: number;
  ensembleSpread: number;
  modelDisagreement: number;
  oodScore: number;
  sourceComplete: boolean;
  isStale: boolean;
}

const DEFAULT_SIM_INPUTS: SimulatorInputs = {
  caseId: 'standalone-sim-001',
  variable: 'precipitation_24h',
  provider: 'ECMWF_ENS_DEMO',
  product: 'UPPER_BASIN_RAINFALL',
  forecastValue: '74.5 mm / 24h',
  lat: 26.5,
  lon: 88.7,
  leadHours: 24,
  ensembleSpread: 1.8,
  modelDisagreement: 2.1,
  oodScore: 0.12,
  sourceComplete: true,
  isStale: false,
};

const STANDALONE_HEALTH: HealthResponse = {
  status: 'standalone_offline',
  mode: 'independent_client_simulator',
  model_training: 'NOT_AUTHORIZED',
  live_ingestion: 'NOT_AUTHORIZED',
};

function evaluateStandaloneCase(sim: SimulatorInputs): ReliabilityResponse {
  const issueTime = '2026-01-10T00:00:00Z';
  const validDate = new Date(Date.parse(issueTime) + sim.leadHours * 3600 * 1000);
  const validTime = validDate.toISOString().replace('.000Z', 'Z');

  let state: ReliabilityState;
  let pBust: number | null;
  const reasons: string[] = [];

  if (!sim.sourceComplete) {
    state = 'ABSTAIN';
    pBust = null;
    reasons.push('INPUT_INCOMPLETE');
  } else if (sim.oodScore >= 0.8) {
    state = 'ABSTAIN';
    pBust = null;
    reasons.push('OUT_OF_SUPPORTED_SCOPE');
  } else if (sim.ensembleSpread >= 1.5 || sim.modelDisagreement >= 2.0) {
    state = 'CAUTION';
    pBust = 0.65;
    reasons.push('ELEVATED_DISAGREEMENT');
  } else {
    state = 'TRUST';
    pBust = 0.2;
    reasons.push('NO_ELEVATED_SIGNAL');
  }

  if (sim.isStale) {
    reasons.push('STALE_DATA_WARNING');
  }

  return {
    prediction_id: `standalone:${sim.caseId}`,
    case_id: sim.caseId,
    issue_time: issueTime,
    valid_time: validTime,
    variable: sim.variable,
    location: { lat: sim.lat, lon: sim.lon },
    state,
    p_bust: pBust,
    abstained: state === 'ABSTAIN',
    advisory_only: true,
    evidence: [
      {
        type: 'standalone_offline_simulator',
        fixture_type: 'MOCKED_UI_PREVIEW',
        features: {
          ensemble_spread: sim.sourceComplete ? sim.ensembleSpread : null,
          model_disagreement: sim.sourceComplete ? sim.modelDisagreement : null,
          source_complete: sim.sourceComplete,
          ood_score: sim.oodScore,
        },
      },
    ],
    provenance: [
      {
        source: 'independent_standalone_html',
        case_id: sim.caseId,
        model: 'deterministic_safety_demo',
        model_status: 'NOT_A_TRAINED_MODEL',
        provider: sim.provider,
        product: sim.product,
      },
    ],
    reason_codes: reasons,
  };
}

export function StandaloneApp() {
  const [mode, setMode] = useState<'PRESETS' | 'SIMULATOR'>('PRESETS');
  const [selectedPresetId, setSelectedPresetId] = useState<string>(MOCKED_PREVIEW_SCENARIOS[0].id);
  const [sim, setSim] = useState<SimulatorInputs>(DEFAULT_SIM_INPUTS);
  const [stateFilter, setStateFilter] = useState<FilterState['state']>('ALL');

  const activePreset = useMemo(
    () =>
      MOCKED_PREVIEW_SCENARIOS.find((s) => s.id === selectedPresetId) ??
      MOCKED_PREVIEW_SCENARIOS[0],
    [selectedPresetId],
  );

  const activeResponse = useMemo(
    () => (mode === 'PRESETS' ? activePreset.response : evaluateStandaloneCase(sim)),
    [mode, activePreset, sim],
  );

  const providerLabel = mode === 'PRESETS' ? activePreset.provider : sim.provider;
  const productLabel = mode === 'PRESETS' ? activePreset.product : sim.product;
  const forecastValueLabel = mode === 'PRESETS' ? activePreset.forecastValue : sim.forecastValue;
  const isStale = mode === 'PRESETS' ? Boolean(activePreset.isStale) : sim.isStale;
  const matchesFilter = stateFilter === 'ALL' || activeResponse.state === stateFilter;
  const leadHours = computeLeadHours(activeResponse.issue_time, activeResponse.valid_time);

  return (
    <div className="app-shell">
      <AdvisoryBanner
        origin="MOCKED_UI_PREVIEW"
        fixtureType="INDEPENDENT_STANDALONE_OFFLINE"
        health={STANDALONE_HEALTH}
      />

      <header className="header-bar">
        <div className="brand-lockup">
          <span className="brand-lockup__eyebrow">
            Team HexArk · Independent Offline Standalone Console
          </span>
          <h1>
            <Shield size={24} color="#38bdf8" aria-hidden="true" />
            CASTGUARD Operations Console
          </h1>
          <p className="brand-lockup__sub">
            Zero-server, zero-CDN standalone HTML build for offline inspection of TRUST, CAUTION,
            and ABSTAIN reliability states.
          </p>
        </div>
        <span className="pill pill--ok">100% OFFLINE · NO BACKEND REQUIRED</span>
      </header>

      <OverviewBar
        response={activeResponse}
        health={STANDALONE_HEALTH}
        backendError={null}
        origin="MOCKED_UI_PREVIEW"
        isStale={isStale}
      />

      <section className="toolbar" aria-label="Standalone mode and simulator controls">
        <div className="toolbar__row">
          <div className="mode-switch" role="group" aria-label="Standalone mode">
            <button
              type="button"
              aria-pressed={mode === 'PRESETS'}
              onClick={() => setMode('PRESETS')}
            >
              Demo Scenarios (5 Presets)
            </button>
            <button
              type="button"
              aria-pressed={mode === 'SIMULATOR'}
              onClick={() => setMode('SIMULATOR')}
            >
              Interactive Safety Simulator
            </button>
          </div>

          <div className="field" style={{ minWidth: '180px' }}>
            <label htmlFor="standalone-state-filter">Filter State</label>
            <select
              id="standalone-state-filter"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value as FilterState['state'])}
            >
              <option value="ALL">All states</option>
              <option value="TRUST">TRUST</option>
              <option value="CAUTION">CAUTION</option>
              <option value="ABSTAIN">ABSTAIN</option>
            </select>
          </div>
        </div>

        {mode === 'PRESETS' ? (
          <div className="field">
            <label htmlFor="preset-select">Select Standalone Scenario</label>
            <select
              id="preset-select"
              value={selectedPresetId}
              onChange={(e) => setSelectedPresetId(e.target.value)}
            >
              {MOCKED_PREVIEW_SCENARIOS.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <div className="filters-grid">
            <div className="field">
              <label htmlFor="sim-spread">
                <SlidersHorizontal size={11} aria-hidden="true" /> Ensemble Spread (≥1.5 Caution)
              </label>
              <input
                id="sim-spread"
                type="number"
                step="0.1"
                min="0"
                max="5"
                value={sim.ensembleSpread}
                onChange={(e) =>
                  setSim({ ...sim, ensembleSpread: Number(e.target.value) || 0 })
                }
                style={{
                  background: 'var(--bg-inset)',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '7px 10px',
                }}
              />
            </div>

            <div className="field">
              <label htmlFor="sim-disagreement">Model Disagreement (≥2.0 Caution)</label>
              <input
                id="sim-disagreement"
                type="number"
                step="0.1"
                min="0"
                max="5"
                value={sim.modelDisagreement}
                onChange={(e) =>
                  setSim({ ...sim, modelDisagreement: Number(e.target.value) || 0 })
                }
                style={{
                  background: 'var(--bg-inset)',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '7px 10px',
                }}
              />
            </div>

            <div className="field">
              <label htmlFor="sim-ood">OOD Score (≥0.80 Abstain)</label>
              <input
                id="sim-ood"
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={sim.oodScore}
                onChange={(e) => setSim({ ...sim, oodScore: Number(e.target.value) || 0 })}
                style={{
                  background: 'var(--bg-inset)',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '7px 10px',
                }}
              />
            </div>

            <div className="field">
              <label htmlFor="sim-complete">Source Completeness</label>
              <select
                id="sim-complete"
                value={String(sim.sourceComplete)}
                onChange={(e) => setSim({ ...sim, sourceComplete: e.target.value === 'true' })}
              >
                <option value="true">Complete (true)</option>
                <option value="false">Incomplete → ABSTAIN</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="sim-lead">Lead Window</label>
              <select
                id="sim-lead"
                value={String(leadHours ?? 24)}
                onChange={(e) => setSim({ ...sim, leadHours: Number(e.target.value) })}
              >
                <option value="24">+24h</option>
                <option value="48">+48h</option>
                <option value="72">+72h</option>
                <option value="96">+96h</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="sim-stale">Cycle Freshness</label>
              <select
                id="sim-stale"
                value={String(sim.isStale)}
                onChange={(e) => setSim({ ...sim, isStale: e.target.value === 'true' })}
              >
                <option value="false">Fresh Cycle</option>
                <option value="true">Stale Cycle Warning</option>
              </select>
            </div>
          </div>
        )}
      </section>

      {isStale && <StaleDataBanner issueTime={activeResponse.issue_time} />}

      {!matchesFilter ? (
        <EmptyFilterState onReset={() => setStateFilter('ALL')} />
      ) : (
        <main style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <section className="dashboard-grid">
            <ReliabilityCard
              response={activeResponse}
              providerLabel={providerLabel}
              productLabel={productLabel}
              forecastValueLabel={forecastValueLabel}
            />
            <BasinMap response={activeResponse} offlineGrid />
          </section>

          <section className="dashboard-grid">
            <EvidencePanel response={activeResponse} />
            <ProvenancePanel response={activeResponse} />
          </section>

          <ChartsPanel response={activeResponse} />
        </main>
      )}

      <footer className="footer-disclaimer">
        <span>
          CASTGUARD complements official forecasts and hydrological warnings. Independent
          standalone HTML build — runs 100% locally in-browser with no external API or CDN calls.
        </span>
        <span className="mono">Branch: feature/aditya-frontend-ui · Owner: Aditya (P4)</span>
      </footer>
    </div>
  );
}

export default StandaloneApp;
