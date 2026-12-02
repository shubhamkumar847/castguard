import { RefreshCw } from 'lucide-react';
import type { DataOrigin, FilterState, PreviewScenario } from '../types/reliability';

interface FilterToolbarProps {
  origin: DataOrigin;
  onOriginChange: (origin: DataOrigin) => void;
  cases: string[];
  selectedCaseId: string;
  onCaseChange: (caseId: string) => void;
  previewScenarios: PreviewScenario[];
  selectedPreviewId: string;
  onPreviewChange: (id: string) => void;
  filters: FilterState;
  onFilterChange: (next: FilterState) => void;
  availableVariables: string[];
  availableProviders: string[];
  availableProducts: string[];
  onRefresh: () => void;
  loading: boolean;
}

export function FilterToolbar({
  origin,
  onOriginChange,
  cases,
  selectedCaseId,
  onCaseChange,
  previewScenarios,
  selectedPreviewId,
  onPreviewChange,
  filters,
  onFilterChange,
  availableVariables,
  availableProviders,
  availableProducts,
  onRefresh,
  loading,
}: FilterToolbarProps) {
  return (
    <section className="toolbar" aria-label="Source selection and dashboard filters">
      <div className="toolbar__row">
        <div className="mode-switch" role="group" aria-label="Data source mode">
          <button
            type="button"
            aria-pressed={origin === 'SYNTHETIC_REPLAY_LIVE_API'}
            onClick={() => onOriginChange('SYNTHETIC_REPLAY_LIVE_API')}
          >
            Live Synthetic Replay API
          </button>
          <button
            type="button"
            aria-pressed={origin === 'MOCKED_UI_PREVIEW'}
            onClick={() => onOriginChange('MOCKED_UI_PREVIEW')}
          >
            Mocked UI State Previews (TRUST / CAUTION / ABSTAIN)
          </button>
        </div>

        <button type="button" className="btn btn--primary" onClick={onRefresh} disabled={loading}>
          <RefreshCw size={14} aria-hidden="true" />
          {loading ? 'Scoring...' : 'Re-score Active Case'}
        </button>
      </div>

      <div className="filters-grid">
        {origin === 'SYNTHETIC_REPLAY_LIVE_API' ? (
          <div className="field">
            <label htmlFor="case-select">Replay Case ID</label>
            <select
              id="case-select"
              value={selectedCaseId}
              onChange={(e) => onCaseChange(e.target.value)}
            >
              {(cases.length ? cases : ['demo-001']).map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <div className="field">
            <label htmlFor="preview-select">Mocked Preview Scenario</label>
            <select
              id="preview-select"
              value={selectedPreviewId}
              onChange={(e) => onPreviewChange(e.target.value)}
            >
              {previewScenarios.map((scenario) => (
                <option key={scenario.id} value={scenario.id}>
                  {scenario.label}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="field">
          <label htmlFor="filter-state">Reliability State</label>
          <select
            id="filter-state"
            value={filters.state}
            onChange={(e) =>
              onFilterChange({ ...filters, state: e.target.value as FilterState['state'] })
            }
          >
            <option value="ALL">All states</option>
            <option value="TRUST">TRUST</option>
            <option value="CAUTION">CAUTION</option>
            <option value="ABSTAIN">ABSTAIN</option>
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-variable">Variable</label>
          <select
            id="filter-variable"
            value={filters.variable}
            onChange={(e) => onFilterChange({ ...filters, variable: e.target.value })}
          >
            <option value="ALL">All variables</option>
            {availableVariables.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-provider">Provider</label>
          <select
            id="filter-provider"
            value={filters.provider}
            onChange={(e) => onFilterChange({ ...filters, provider: e.target.value })}
          >
            <option value="ALL">All providers</option>
            {availableProviders.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-product">Product</label>
          <select
            id="filter-product"
            value={filters.product}
            onChange={(e) => onFilterChange({ ...filters, product: e.target.value })}
          >
            <option value="ALL">All products</option>
            {availableProducts.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-lead">Lead Window</label>
          <select
            id="filter-lead"
            value={filters.leadHours}
            onChange={(e) => onFilterChange({ ...filters, leadHours: e.target.value })}
          >
            <option value="ALL">Any lead time</option>
            <option value="24">+24h</option>
            <option value="48">+48h</option>
            <option value="72">+72h</option>
          </select>
        </div>
      </div>
    </section>
  );
}
