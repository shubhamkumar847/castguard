import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import type { ReliabilityResponse } from '../types/reliability';
import { extractFixtureType } from '../utils/formatters';

interface ProvenancePanelProps {
  response: ReliabilityResponse;
}

export function ProvenancePanel({ response }: ProvenancePanelProps) {
  const [showRaw, setShowRaw] = useState(false);
  const prov = response.provenance[0] ?? {};

  return (
    <article className="card" aria-label="Provenance and raw payload audit">
      <div className="card__header">
        <div>
          <h2 className="card__title">Provenance & Contract Audit</h2>
          <p className="card__subtitle">
            Traceability metadata for prediction {response.prediction_id}
          </p>
        </div>
        <button
          type="button"
          className="btn"
          aria-expanded={showRaw}
          onClick={() => setShowRaw((prev) => !prev)}
        >
          {showRaw ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          {showRaw ? 'Hide JSON' : 'Inspect JSON'}
        </button>
      </div>

      <dl className="detail-pairs">
        <div className="detail-pair">
          <dt>Prediction ID</dt>
          <dd>{response.prediction_id}</dd>
        </div>
        <div className="detail-pair">
          <dt>Fixture / Data Label</dt>
          <dd>{extractFixtureType(response)}</dd>
        </div>
        <div className="detail-pair">
          <dt>Model & Readiness</dt>
          <dd>
            {String(prov.model ?? 'unspecified')} ({String(prov.model_status ?? 'UNKNOWN')})
          </dd>
        </div>
        <div className="detail-pair">
          <dt>Advisory Boundary</dt>
          <dd>advisory_only = {String(response.advisory_only)}</dd>
        </div>
      </dl>

      {typeof prov.note === 'string' && prov.note && (
        <p className="card__subtitle">{prov.note}</p>
      )}

      {showRaw && (
        <pre className="raw-json" aria-label="Raw API response JSON">
          {JSON.stringify(response, null, 2)}
        </pre>
      )}
    </article>
  );
}
