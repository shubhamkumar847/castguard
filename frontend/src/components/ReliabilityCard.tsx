import { AlertTriangle, CheckCircle2, Lock, OctagonAlert } from 'lucide-react';
import type { ReliabilityResponse } from '../types/reliability';
import {
  computeLeadHours,
  formatPBust,
  formatUtcTimestamp,
  STATE_META,
} from '../utils/formatters';

interface ReliabilityCardProps {
  response: ReliabilityResponse;
  providerLabel: string;
  productLabel: string;
  forecastValueLabel: string;
}

export function ReliabilityCard({
  response,
  providerLabel,
  productLabel,
  forecastValueLabel,
}: ReliabilityCardProps) {
  const meta = STATE_META[response.state];
  const pBust = formatPBust(response);
  const leadHours = computeLeadHours(response.issue_time, response.valid_time);

  const StateIcon =
    response.state === 'TRUST'
      ? CheckCircle2
      : response.state === 'CAUTION'
        ? AlertTriangle
        : OctagonAlert;

  const meterColor =
    response.state === 'TRUST'
      ? 'var(--status-trust)'
      : response.state === 'CAUTION'
        ? 'var(--status-caution)'
        : 'var(--status-abstain)';

  return (
    <article
      className={`card reliability-card--${response.state}`}
      aria-label="Forecast reliability assessment"
    >
      <div className="card__header">
        <div>
          <h2 className="card__title">Reliability Assessment</h2>
          <p className="card__subtitle">{meta.headline}</p>
        </div>
        <span className={`state-badge state-badge--${response.state}`}>
          <StateIcon size={15} aria-hidden="true" />
          {meta.badgeText}
        </span>
      </div>

      <div className="pbust-panel">
        <div className="pbust-panel__top">
          <span className="pbust-panel__label">P(BUST) — Forecast-Error Probability</span>
          <span className="pbust-panel__value" data-testid="pbust-value">
            {pBust.display}
          </span>
        </div>

        {pBust.withheld ? (
          <div className="abstain-lock" role="status">
            <Lock size={16} aria-hidden="true" />
            <span>
              Probability withheld because CASTGUARD abstained (<code>state = ABSTAIN</code>).
              Abstention indicates missing data or out-of-scope conditions — never interpret it as
              low risk.
            </span>
          </div>
        ) : (
          <div
            className="pbust-meter"
            role="progressbar"
            aria-label="Forecast-error probability P(BUST)"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={pBust.percent ?? 0}
          >
            <div
              className="pbust-meter__fill"
              style={{ width: `${pBust.percent ?? 0}%`, backgroundColor: meterColor }}
            />
          </div>
        )}
      </div>

      <p className="card__subtitle">{meta.guidance}</p>

      <dl className="detail-pairs">
        <div className="detail-pair">
          <dt>Provider / Product</dt>
          <dd>
            {providerLabel} · {productLabel}
          </dd>
        </div>
        <div className="detail-pair">
          <dt>Forecast Variable & Value</dt>
          <dd>
            {response.variable} ({forecastValueLabel})
          </dd>
        </div>
        <div className="detail-pair">
          <dt>Issue Time (t0)</dt>
          <dd>{formatUtcTimestamp(response.issue_time)}</dd>
        </div>
        <div className="detail-pair">
          <dt>Valid Window & Lead</dt>
          <dd>
            {formatUtcTimestamp(response.valid_time)}
            {leadHours !== null ? ` (+${leadHours}h)` : ''}
          </dd>
        </div>
      </dl>
    </article>
  );
}
