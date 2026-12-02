import { useState } from 'react';
import { Check, Copy, Download } from 'lucide-react';
import type { ReliabilityResponse } from '../types/reliability';
import { extractFixtureType } from '../utils/formatters';

interface ProvenancePanelProps {
  response: ReliabilityResponse;
}

export function ProvenancePanel({ response }: ProvenancePanelProps) {
  const [tab, setTab] = useState<'response' | 'provenance'>('response');
  const [copied, setCopied] = useState(false);
  const prov = response.provenance[0] ?? {};

  const jsonPayload =
    tab === 'response'
      ? JSON.stringify(response, null, 2)
      : JSON.stringify(
          {
            prediction_id: response.prediction_id,
            case_id: response.case_id,
            fixture_type: extractFixtureType(response),
            advisory_only: response.advisory_only,
            provenance: response.provenance,
            evidence: response.evidence,
          },
          null,
          2,
        );

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(jsonPayload);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const handleDownload = () => {
    const blob = new Blob([jsonPayload], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `castguard-${response.case_id}-${tab}.json`;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  return (
    <article className="card" id="response" aria-label="Provenance and JSON payload">
      <div className="card__header">
        <div>
          <h2 className="card__title">Data Record &amp; Provenance</h2>
          <p className="card__subtitle mono">
            {response.prediction_id} · {extractFixtureType(response)} ·{' '}
            {String(prov.model_status ?? 'PROTOTYPE')}
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="btn"
            aria-pressed={tab === 'response'}
            onClick={() => setTab('response')}
          >
            Response JSON
          </button>
          <button
            type="button"
            className="btn"
            aria-pressed={tab === 'provenance'}
            onClick={() => setTab('provenance')}
          >
            Provenance
          </button>
          <button type="button" className="btn" onClick={() => void handleCopy()}>
            {copied ? <Check size={13} /> : <Copy size={13} />}
            {copied ? 'Copied' : 'Copy'}
          </button>
          <button type="button" className="btn" onClick={handleDownload}>
            <Download size={13} />
            Export
          </button>
        </div>
      </div>

      <pre className="raw-json-dark" aria-label="Raw API response JSON">
        {jsonPayload}
      </pre>
    </article>
  );
}
