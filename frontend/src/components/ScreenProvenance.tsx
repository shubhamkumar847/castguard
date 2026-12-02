import { Database, ShieldAlert } from 'lucide-react';
import coverageReport from '../../../data/DATASET_V1_COVERAGE_REPORT.json';
import provenanceManifest from '../../../data/PROVENANCE_MANIFEST.json';
import type { ReliabilityResponse, UserAudienceMode } from '../types/reliability';

interface ScreenProvenanceProps {
  activeResponse: ReliabilityResponse | null;
  audienceMode: UserAudienceMode;
}

export function ScreenProvenance({ activeResponse, audienceMode }: ScreenProvenanceProps) {
  const defaultOpen = audienceMode === 'hydrologist';

  return (
    <div className="sci-shell">
      <section className="card" aria-label="Provenance and data lineage">
        <div className="sci-card-head">
          <div>
            <h2>
              <Database size={19} aria-hidden="true" /> Screen 3 — Provenance &amp; Hydrologist Audit
            </h2>
            <p className="muted-note">
              Traceable data sources, SHA-256 verification checksums, decoders, QC flags, and known
              physical caveats.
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
                  <strong>Single NWP Member Only:</strong> Pairings use NOAA GEFSv12 control member{' '}
                  <code>c00</code> only. Second NWP sources are not yet ingested or evaluated.
                </li>
                <li>
                  <strong>Model &amp; Threshold Status:</strong>{' '}
                  <code>gate_status = {provenanceManifest.gate_status}</code> ·{' '}
                  <code>bust_threshold_status = {provenanceManifest.bust_threshold_status}</code> ·{' '}
                  <code>model_training_status = {provenanceManifest.model_training_status}</code>.
                </li>
              </ul>
            </div>
          </div>
        </details>

        <details className="expert-disclosure" open={defaultOpen}>
          <summary>1. Data Sources, Versions &amp; SHA-256 Raw Artifacts</summary>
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
                <dt>Spatial Support</dt>
                <dd>{provenanceManifest.candidate_pairing.spatial_support}</dd>
              </div>
              <div className="tech-item">
                <dt>Active UI API Provenance</dt>
                <dd>
                  {activeResponse?.provenance[0]
                    ? `${activeResponse.provenance[0].source} / ${activeResponse.provenance[0].model} (${activeResponse.provenance[0].model_status})`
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

        <details className="expert-disclosure" open={defaultOpen}>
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
