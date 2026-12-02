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

  const arcValue = !pBust.withheld && typeof response.p_bust === 'number' ? response.p_bust : 0;

  return (
    <article
      className={`card reliability-card--${response.state}`}
      aria-label="Forecast reliability assessment"
    >
      <div className="card__header">
        <div>
          <h2 className="card__title">Reliability / Output</h2>
          <p className="card__subtitle">{meta.headline}</p>
        </div>
        <span className={`state-badge state-badge--${response.state}`}>
          <StateIcon size={14} aria-hidden="true" />
          {meta.badgeText}
        </span>
      </div>

      <div className="result-state-headline">
        <span className="result-state-word">{response.state}</span>
        <span className="card__subtitle">
          {pBust.withheld
            ? 'Probability withheld · review required'
            : 'Deterministic demo state · advisory only'}
        </span>
      </div>

      <div
        className="probability-visual"
        role="img"
        aria-label={
          pBust.withheld
            ? 'P(BUST) withheld due to ABSTAIN'
            : `Illustrative P(BUST): ${pBust.percent ?? 0}%`
        }
      >
        <svg viewBox="0 0 410 235" aria-hidden="true">
          <path className="gauge-track" d="M30 205A175 175 0 0 1 380 205" />
          <path
            className="gauge-fill"
            d="M30 205A175 175 0 0 1 380 205"
            pathLength="100"
            strokeDasharray={`${!pBust.withheld ? arcValue * 100 : 0} 100`}
          />
          {Array.from({ length: 21 }, (_, i) => {
            const a = Math.PI + (i * Math.PI) / 20;
            const lit = !pBust.withheld && i <= arcValue * 20;
            return (
              <line
                key={i}
                x1={205 + Math.cos(a) * 188}
                y1={205 + Math.sin(a) * 188}
                x2={205 + Math.cos(a) * (i % 5 === 0 ? 198 : 193)}
                y2={205 + Math.sin(a) * (i % 5 === 0 ? 198 : 193)}
                stroke="currentColor"
                opacity={lit ? '0.9' : '0.24'}
              />
            );
          })}
        </svg>
        <div className={`gauge-value ${pBust.withheld ? 'withheld' : ''}`}>
          {pBust.withheld ? (
            'Withheld'
          ) : (
            <>
              {pBust.percent}
              <small style={{ fontSize: '36%', marginLeft: '4px' }}>%</small>
            </>
          )}
          <span>P(BUST) · FORECAST-ERROR PROBABILITY</span>
        </div>
        <div className="gauge-endpoints">
          <span>0</span>
          <span>1</span>
        </div>
      </div>

      <div className="pbust-readout-bar">
        <span className="pbust-panel__label">P(BUST) — Forecast-Error Probability</span>
        <span className="pbust-panel__value" data-testid="pbust-value">
          {pBust.display}
        </span>
      </div>

      {pBust.withheld ? (
        <div className="abstain-lock" role="status">
          <Lock size={16} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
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
            style={{
              width: `${pBust.percent ?? 0}%`,
              backgroundColor:
                response.state === 'TRUST' ? '#6ee7b7' : '#fde68a',
            }}
          />
        </div>
      )}

      <p className="card__subtitle" style={{ color: '#ffffff' }}>
        {meta.guidance}
      </p>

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
