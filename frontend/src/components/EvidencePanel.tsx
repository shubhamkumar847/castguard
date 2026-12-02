import type { ReliabilityResponse } from '../types/reliability';
import {
  extractPrimaryFeatures,
  REASON_CODE_DESCRIPTIONS,
} from '../utils/formatters';

interface EvidencePanelProps {
  response: ReliabilityResponse;
}

const THRESHOLD_META: Record<string, { label: string; rule: number; max: number }> = {
  ensemble_spread: { label: 'Ensemble spread', rule: 1.5, max: 3.0 },
  model_disagreement: { label: 'Model disagreement', rule: 2.0, max: 4.0 },
  ood_score: { label: 'Out-of-distribution score', rule: 0.8, max: 1.0 },
};

function formatMetricValue(val: unknown): string {
  if (val === null || val === undefined) return 'MISSING (null)';
  if (typeof val === 'boolean') return val ? 'COMPLETE (true)' : 'INCOMPLETE (false)';
  if (typeof val === 'number') return val.toFixed(2);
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
          <h2 className="card__title">Evidence Signals &amp; Reason Codes</h2>
          <p className="card__subtitle">
            Issue-time (t0) diagnostic scales supporting {response.state}
          </p>
        </div>
        {sourceComplete === false && (
          <span className="pill pill--offline">MISSING DATA ≠ LOW RISK</span>
        )}
      </div>

      <div>
        {featureEntries.map(([key, val]) => {
          const meta = THRESHOLD_META[key];
          if (meta && typeof val === 'number') {
            const pct = Math.min(100, Math.max(0, (val / meta.max) * 100));
            const rulePct = Math.min(100, (meta.rule / meta.max) * 100);
            return (
              <div className="lab-signal" key={key}>
                <div className="signal-top">
                  <span className="signal-name">{meta.label}</span>
                  <span className="signal-num">{val.toFixed(2)}</span>
                </div>
                <div className="data-scale" aria-hidden="true">
                  <span className="scale-fill" style={{ width: `${pct}%` }} />
                  <span className="scale-threshold" style={{ left: `${rulePct}%` }} />
                </div>
                <div className="scale-labels">
                  <span>0</span>
                  <span>DEMO RULE ≥ {meta.rule}</span>
                  <span>{meta.max.toFixed(1)}</span>
                </div>
              </div>
            );
          }

          return (
            <div className="detail-pair" key={key} style={{ marginTop: '8px' }}>
              <dt>{key}</dt>
              <dd>{formatMetricValue(val)}</dd>
            </div>
          );
        })}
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
