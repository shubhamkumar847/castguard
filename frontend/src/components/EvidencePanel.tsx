import type { ReliabilityResponse } from '../types/reliability';
import {
  extractPrimaryFeatures,
  REASON_CODE_DESCRIPTIONS,
} from '../utils/formatters';

interface EvidencePanelProps {
  response: ReliabilityResponse;
}

function formatMetricValue(val: unknown): string {
  if (val === null || val === undefined) {
    return 'MISSING (null)';
  }
  if (typeof val === 'boolean') {
    return val ? 'COMPLETE (true)' : 'INCOMPLETE (false)';
  }
  if (typeof val === 'number') {
    return val.toFixed(2);
  }
  return String(val);
}

export function EvidencePanel({ response }: EvidencePanelProps) {
  const features = extractPrimaryFeatures(response);
  const featureEntries = Object.entries(features);
  const sourceComplete = features.source_complete;

  return (
    <article className="card" aria-label="Reliability evidence and reason codes">
      <div className="card__header">
        <div>
          <h2 className="card__title">Evidence & Reason Codes</h2>
          <p className="card__subtitle">
            Issue-time (t0) diagnostic signals supporting the {response.state} decision
          </p>
        </div>
        {sourceComplete === false && (
          <span className="pill pill--offline">MISSING DATA ≠ LOW RISK</span>
        )}
      </div>

      <div className="evidence-grid">
        {featureEntries.length > 0 ? (
          featureEntries.map(([key, val]) => (
            <div className="detail-pair" key={key}>
              <dt>{key}</dt>
              <dd>{formatMetricValue(val)}</dd>
            </div>
          ))
        ) : (
          <div className="detail-pair">
            <dt>Features</dt>
            <dd>No feature evidence attached</dd>
          </div>
        )}
      </div>

      <div>
        <h3 className="metric-tile__label" style={{ marginBottom: '8px' }}>
          Triggered Reason Codes
        </h3>
        <ul className="reason-list">
          {response.reason_codes.map((code) => (
            <li className="reason-item" key={code}>
              <div className="reason-item__code">{code}</div>
              <p className="reason-item__desc">
                {REASON_CODE_DESCRIPTIONS[code] ??
                  'Engine reason code returned by reliability evaluator.'}
              </p>
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}
