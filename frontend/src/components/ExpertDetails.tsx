import { useState } from 'react';
import { Check, ChevronDown, Copy } from 'lucide-react';
import type { ReliabilityResponse } from '../types/reliability';
import {
  extractFixtureType,
  extractPrimaryFeatures,
  formatExpertPBust,
} from '../utils/formatters';

interface ExpertDetailsProps {
  response: ReliabilityResponse;
  summaryLabel?: string;
}

export function ExpertDetails({
  response,
  summaryLabel = 'Expert details (technical state, reason codes & provenance)',
}: ExpertDetailsProps) {
  const [copied, setCopied] = useState(false);
  const features = extractPrimaryFeatures(response);
  const prov = response.provenance[0] ?? {};
  const rawJson = JSON.stringify(response, null, 2);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(rawJson);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <details className="expert-disclosure">
      <summary>
        <span>{summaryLabel}</span>
        <ChevronDown size={18} aria-hidden="true" />
      </summary>

      <div className="expert-body">
        <p className="muted-note">
          Technical payload fields returned by the backend API. In synthetic replay mode,{' '}
          <code>p_bust</code> is <code>null</code> because no trained model exists.
        </p>

        <dl className="tech-grid">
          <div className="tech-item">
            <dt>State / Abstained</dt>
            <dd>
              {response.state} (abstained={String(response.abstained)})
            </dd>
          </div>
          <div className="tech-item">
            <dt>p_bust (Raw API)</dt>
            <dd data-testid="expert-pbust-value">{formatExpertPBust(response)}</dd>
          </div>
          <div className="tech-item">
            <dt>Case / Prediction ID</dt>
            <dd>
              {response.case_id} · {response.prediction_id}
            </dd>
          </div>
          <div className="tech-item">
            <dt>Coordinates / Variable</dt>
            <dd>
              {response.location.lat}, {response.location.lon} · {response.variable}
            </dd>
          </div>
          <div className="tech-item">
            <dt>Fixture Type</dt>
            <dd>{extractFixtureType(response)}</dd>
          </div>
          <div className="tech-item">
            <dt>Advisory Only</dt>
            <dd>{String(response.advisory_only)}</dd>
          </div>
          <div className="tech-item">
            <dt>Model / Status</dt>
            <dd>
              {String(prov.model ?? 'unspecified')} ({String(prov.model_status ?? 'UNKNOWN')})
            </dd>
          </div>
          <div className="tech-item">
            <dt>Reason Codes</dt>
            <dd>{response.reason_codes.join(', ') || 'None'}</dd>
          </div>
        </dl>

        <div>
          <strong>API Evidence Features (t0):</strong>
          <dl className="tech-grid" style={{ marginTop: '8px' }}>
            {Object.entries(features).map(([k, v]) => (
              <div className="tech-item" key={k}>
                <dt>{k}</dt>
                <dd>{v === null ? 'null' : String(v)}</dd>
              </div>
            ))}
          </dl>
        </div>

        {typeof prov.note === 'string' && prov.note && (
          <p className="muted-note">
            <strong>Provenance note:</strong> {prov.note}
          </p>
        )}

        <div>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: '8px',
            }}
          >
            <strong>Raw API Response JSON</strong>
            <button
              type="button"
              className="btn"
              style={{ minHeight: '40px', padding: '6px 12px', fontSize: '0.88rem' }}
              onClick={() => void handleCopy()}
            >
              {copied ? <Check size={15} /> : <Copy size={15} />}
              {copied ? 'Copied' : 'Copy JSON'}
            </button>
          </div>
          <pre className="raw-json">{rawJson}</pre>
        </div>
      </div>
    </details>
  );
}
