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
    <section
      className="data-record chapter"
      id="response"
      aria-labelledby="record-title"
    >
      <div className="chapter-topline">
        <p className="kicker">01.1 / Complete Data Record &amp; Provenance</p>
        <span>NOTHING FILTERED · NOTHING OMITTED</span>
      </div>

      <div className="record-head">
        <h2 id="record-title">
          Every field.
          <br />
          Every reason.
        </h2>
        <p>
          Prediction ID: <strong>{response.prediction_id}</strong> · Fixture:{' '}
          <strong>{extractFixtureType(response)}</strong>
          <br />
          Model: <strong>{String(prov.model ?? 'unspecified')}</strong> (
          {String(prov.model_status ?? 'UNKNOWN')}) · advisory_only ={' '}
          <strong>{String(response.advisory_only)}</strong>
          {typeof prov.note === 'string' && prov.note ? (
            <>
              <br />
              {prov.note}
            </>
          ) : null}
        </p>
      </div>

      <div className="record-toolbar">
        <div className="record-tabs" role="tablist" aria-label="JSON record tabs">
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'response'}
            onClick={() => setTab('response')}
          >
            Raw API Response
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'provenance'}
            onClick={() => setTab('provenance')}
          >
            Provenance &amp; Evidence Ledger
          </button>
        </div>

        <div className="record-buttons">
          <button type="button" onClick={() => void handleCopy()}>
            {copied ? <Check size={13} /> : <Copy size={13} />}
            {copied ? 'Copied' : 'Copy JSON'}
          </button>
          <button type="button" onClick={handleDownload}>
            <Download size={13} />
            Export JSON
          </button>
        </div>
      </div>

      <pre className="raw-json" aria-label="Raw API response JSON">
        {jsonPayload}
      </pre>
    </section>
  );
}
