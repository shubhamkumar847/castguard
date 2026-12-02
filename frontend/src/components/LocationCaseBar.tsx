import { MapPin, RefreshCw } from 'lucide-react';

interface LocationCaseBarProps {
  cases: string[];
  selectedCaseId: string;
  onCaseChange: (caseId: string) => void;
  onCheck: () => void;
  loading: boolean;
}

export function LocationCaseBar({
  cases,
  selectedCaseId,
  onCaseChange,
  onCheck,
  loading,
}: LocationCaseBarProps) {
  return (
    <section className="card" aria-label="Select replay check">
      <div className="controls-grid">
        <div className="location-note">
          <strong style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <MapPin size={16} aria-hidden="true" /> Village / district selection:
          </strong>{' '}
          Not available yet. The current backend API scores saved replay case IDs instead of
          village names.
        </div>

        <div className="field">
          <label htmlFor="case-select">Demo replay case</label>
          <select
            id="case-select"
            value={selectedCaseId}
            onChange={(e) => onCaseChange(e.target.value)}
            disabled={loading}
          >
            {(cases.length > 0 ? cases : ['demo-001']).map((id) => (
              <option key={id} value={id}>
                {id}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          className="btn btn--primary"
          onClick={onCheck}
          disabled={loading}
        >
          <RefreshCw size={18} aria-hidden="true" />
          {loading ? 'Checking reliability…' : 'Check Forecast Reliability'}
        </button>
      </div>
    </section>
  );
}
