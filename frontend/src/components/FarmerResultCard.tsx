import { AlertTriangle, Calendar, CheckCircle2, ShieldQuestion } from 'lucide-react';
import type { ReliabilityResponse } from '../types/reliability';
import {
  computeLeadHours,
  FARMER_STATE_COPY,
  formatReadableDateTime,
  PLAIN_REASON_EXPLANATIONS,
} from '../utils/formatters';

interface FarmerResultCardProps {
  response: ReliabilityResponse;
}

export function FarmerResultCard({ response }: FarmerResultCardProps) {
  const copy = FARMER_STATE_COPY[response.state];
  const leadHours = computeLeadHours(response.issue_time, response.valid_time);

  const StateIcon =
    response.state === 'TRUST'
      ? CheckCircle2
      : response.state === 'CAUTION'
        ? AlertTriangle
        : ShieldQuestion;

  return (
    <article
      className={`card result-card--${response.state}`}
      aria-label="Forecast reliability summary"
    >
      <p className="question-label">
        Can I rely on this forecast enough to make a decision for my field?
      </p>

      <span className={`state-pill state-pill--${response.state}`} data-testid="farmer-state-pill">
        <StateIcon size={20} aria-hidden="true" />
        {copy.badgeLabel} ({response.state})
      </span>

      <h2 className="result-headline">{copy.headline}</h2>

      <p>{copy.explanation}</p>

      <div className="next-step-box">
        <strong>Suggested next step:</strong> {copy.nextStep}
      </div>

      {response.reason_codes.length > 0 && (
        <div>
          <strong style={{ fontSize: '0.95rem' }}>Why this status:</strong>
          <ul className="reason-plain-list">
            {response.reason_codes.map((code) => (
              <li key={code}>
                {PLAIN_REASON_EXPLANATIONS[code] ?? `Reported check signal: ${code}.`}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="window-box">
        <strong style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <Calendar size={17} aria-hidden="true" /> Checked forecast window
        </strong>
        <span>
          <strong>Issued:</strong> {formatReadableDateTime(response.issue_time)}
        </span>
        <span>
          <strong>Valid until:</strong> {formatReadableDateTime(response.valid_time)}
          {leadHours !== null ? ` (+${leadHours} hours ahead)` : ''}
        </span>
        <span className="muted-note">
          Multi-day forecast outlook is not available yet — this API checks one replay window at a
          time and does not supply weather amounts.
        </span>
      </div>

      <p className="muted-note">
        <strong>Important:</strong> Forecast reliability tells you how trustworthy the weather
        forecast looks — not whether rain or flooding will occur.
      </p>

      <div className="imd-box">
        <strong>For severe weather or flood safety:</strong> Always follow official{' '}
        <a href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer">
          India Meteorological Department (IMD)
        </a>{' '}
        warnings and local authorities.
      </div>
    </article>
  );
}
