import { Database, ShieldAlert } from 'lucide-react';
import coverageReport from '../../../data/DATASET_V1_COVERAGE_REPORT.json';
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type {
  ContractMetadataResponse,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';
import { extractProvenanceList } from '../utils/formatters';

interface ScreenProvenanceProps {
  activeResponse: ReliabilityResponse | null;
  readiness?: ReadinessResponse | null;
  contractMetadata?: ContractMetadataResponse | null;
}

export function ScreenProvenance({
  activeResponse,
  readiness,
  contractMetadata,
}: ScreenProvenanceProps) {
  const activeProvList = activeResponse ? extractProvenanceList(activeResponse) : [];
  const firstProv = activeProvList[0];

  return (
    <div className="sci-shell">
      <section className="card" aria-label="Provenance and data lineage">
        <div className="sci-card-head">
          <div>
            <h2>
              <Database size={19} aria-hidden="true" /> Screen 3 — Provenance &amp; Data Audit
            </h2>
            <p className="muted-note">
              Traceable data sources, FastAPI gate telemetry, SHA-256 verification checksums,
              decoders, QC flags, and known physical caveats.
            </p>
          </div>
          <span className="sci-tag">manifest v{provenanceManifest.manifest_version}</span>
        </div>

        <details className="expert-disclosure" open>
          <summary>Known Physical &amp; Temporal Caveats (Read Before Operational Interpretation)</summary>
          <div className="expert-body">
            <div className="notice-banner" role="note">
              <ShieldAlert
                size={20}
                color="var(--brand-green)"
                aria-hidden="true"
                style={{ flexShrink: 0, marginTop: '2px' }}
              />
              <ul className="reason-plain-list" style={{ margin: 0 }}>
                <li>
                  <strong>IMD Time-Coordinate Convention:</strong> IMD NetCDF <code>TIME</code>{' '}
                  metadata stamps <code>00:00 UTC</code> without <code>time_bounds</code>; official
                  IMD/GEE documentation defines date <code>YYYY-MM-DD</code> as 24h accumulated
                  rainfall ending <strong>03:00 UTC = 08:30 IST</strong> on that date.
                </li>
                <li>
                  <strong>Point vs. Basin Support:</strong> Validated artifacts cover{' '}
                  <code>point: 26.5°N, 88.75°E</code> (single nearest 0.25° grid cell only) —{' '}
                  <strong>NOT</strong> a Teesta catchment or basin average.
                </li>
                <li>
                  <strong>FastAPI C1–C5 Readiness &amp; Gates:</strong>{' '}
                  <code>
                    fallback_mode = {readiness?.fallback_mode ?? 'FAIL_CLOSED_ABSTAIN'}
                  </code>{' '}
                  · <code>c4_approved = {String(readiness?.c4_approved ?? false)}</code> ·{' '}
                  <code>c5_approved = {String(readiness?.c5_approved ?? false)}</code> ·{' '}
                  <code>open_gates = {JSON.stringify(contractMetadata?.open_gates ?? { C4: 'OPEN', C5: 'OPEN' })}</code>.
                </li>
              </ul>
            </div>
          </div>
        </details>

        <details className="expert-disclosure" open>
          <summary>1. Live Backend Provenance &amp; SHA-256 Raw Artifacts</summary>
          <div className="expert-body">
            <dl className="tech-grid">
              <div className="tech-item">
                <dt>Forecast Source</dt>
                <dd>{provenanceManifest.candidate_pairing.forecast}</dd>
              </div>
              <div className="tech-item">
                <dt>Verification Source</dt>
                <dd>{provenanceManifest.candidate_pairing.verification}</dd>
              </div>
              <div className="tech-item">
                <dt>Input Provenance SHA-256</dt>
                <dd>{activeResponse?.input_provenance_sha256 ?? 'Not scored yet'}</dd>
              </div>
              <div className="tech-item">
                <dt>Active Backend Service Info</dt>
                <dd>
                  {firstProv
                    ? `${String(firstProv.source ?? firstProv.policy_id ?? 'backend/app')} · ${String(firstProv.model ?? activeResponse?.model_version ?? 'UNAPPROVED_MODEL')} (${activeResponse?.feature_schema_version ?? 'v1'})`
                    : readiness
                      ? `readiness: ${readiness.service_status} (policy: ${readiness.threshold_policy})`
                      : 'No active API score response loaded'}
                </dd>
              </div>
            </dl>

            <div className="table-wrap">
              <table className="sci-table">
                <thead>
                  <tr>
                    <th>Artifact ID</th>
                    <th>Format</th>
                    <th>Size (Bytes)</th>
                    <th>SHA-256 Digest</th>
                  </tr>
                </thead>
                <tbody>
                  {provenanceManifest.raw_artifacts.map((art) => (
                    <tr key={art.id}>
                      <td className="mono">{art.id}</td>
                      <td>{art.file_format}</td>
                      <td className="mono">{art.size_bytes.toLocaleString()}</td>
                      <td className="mono">{art.sha256}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </details>

        <details className="expert-disclosure" open>
          <summary>2. Decoders, Cross-Check &amp; Quality-Control (QC) Flags</summary>
          <div className="expert-body">
            <dl className="tech-grid">
              <div className="tech-item">
                <dt>IMD Decoder</dt>
                <dd>{provenanceManifest.decoder_verification.imd_decoder}</dd>
              </div>
              <div className="tech-item">
                <dt>GEFS Custom Decoder</dt>
                <dd>{provenanceManifest.decoder_verification.gefs_custom_decoder}</dd>
              </div>
              <div className="tech-item">
                <dt>ecCodes Cross-Check</dt>
                <dd>
                  {provenanceManifest.decoder_verification.gefs_standard_crosscheck.tool} · msgs{' '}
                  {provenanceManifest.decoder_verification.gefs_standard_crosscheck.messages_compared}{' '}
                  ({provenanceManifest.decoder_verification.gefs_standard_crosscheck.grid_points_per_message.toLocaleString()}{' '}
                  pts/msg,{' '}
                  <code>
                    max_abs_diff ={' '}
                    {
                      provenanceManifest.decoder_verification.gefs_standard_crosscheck
                        .max_abs_diff_all_messages
                    }
                  </code>
                  )
                </dd>
              </div>
              <div className="tech-item">
                <dt>Dataset v1 QC Counters</dt>
                <dd>
                  scheduled={coverageReport.coverage.scheduled_cases}, clean=
                  {coverageReport.coverage.included_clean_cases}, excluded=
                  {coverageReport.coverage.excluded_cases}, duplicates=
                  {coverageReport.coverage.duplicate_case_ids}, noise_clamped=
                  {coverageReport.coverage.quantization_noise_clamped_cases}
                </dd>
              </div>
            </dl>
          </div>
        </details>
      </section>
    </div>
  );
}
