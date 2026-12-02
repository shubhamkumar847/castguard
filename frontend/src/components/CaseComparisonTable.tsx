import { AlertTriangle, CheckCircle2, OctagonAlert } from 'lucide-react';
import type { ReliabilityResponse, ReliabilityState } from '../types/reliability';
import { computeLeadHours, formatPBust } from '../utils/formatters';

export interface AssessmentItem {
  id: string;
  provider: string;
  product: string;
  forecastValue: string;
  isStale: boolean;
  response: ReliabilityResponse;
}

interface CaseComparisonTableProps {
  items: AssessmentItem[];
  totalCount: number;
  selectedId: string;
  onSelect: (id: string) => void;
}

function StateChip({ state }: { state: ReliabilityState }) {
  const Icon =
    state === 'TRUST' ? CheckCircle2 : state === 'CAUTION' ? AlertTriangle : OctagonAlert;
  return (
    <span className={`state-badge state-badge--${state}`}>
      <Icon size={13} aria-hidden="true" />
      {state}
    </span>
  );
}

export function CaseComparisonTable({
  items,
  totalCount,
  selectedId,
  onSelect,
}: CaseComparisonTableProps) {
  return (
    <article className="card" aria-label="Source and multi-case reliability comparison">
      <div className="card__header">
        <div>
          <h2 className="card__title">Source &amp; Case Comparison</h2>
          <p className="card__subtitle">
            Showing {items.length} of {totalCount} assessments · click any row to inspect details
          </p>
        </div>
      </div>

      <div className="table-wrap">
        <table className="comparison-table">
          <thead>
            <tr>
              <th scope="col">Case ID</th>
              <th scope="col">State</th>
              <th scope="col">P(BUST)</th>
              <th scope="col">Variable</th>
              <th scope="col">Provider / Product</th>
              <th scope="col">Lead</th>
              <th scope="col">Reason Codes</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => {
              const pBust = formatPBust(item.response);
              const lead = computeLeadHours(
                item.response.issue_time,
                item.response.valid_time,
              );
              const isSelected = item.id === selectedId;
              return (
                <tr
                  key={item.id}
                  className={isSelected ? 'is-selected' : undefined}
                  onClick={() => onSelect(item.id)}
                >
                  <td className="mono">
                    <button
                      type="button"
                      className="row-select-btn"
                      aria-pressed={isSelected}
                      onClick={(e) => {
                        e.stopPropagation();
                        onSelect(item.id);
                      }}
                    >
                      {item.response.case_id}
                    </button>
                  </td>
                  <td>
                    <StateChip state={item.response.state} />
                  </td>
                  <td className="mono">{pBust.display}</td>
                  <td className="mono">{item.response.variable}</td>
                  <td>
                    <span className="mono">{item.provider}</span> · {item.product}
                  </td>
                  <td className="mono">{lead !== null ? `+${lead}h` : '—'}</td>
                  <td className="mono">{item.response.reason_codes.join(', ')}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </article>
  );
}
