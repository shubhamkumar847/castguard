import { AlertTriangle, Calendar, CheckCircle2, ShieldQuestion } from 'lucide-react';
import type { LanguageStrings } from '../i18n/translations';
import type { ReliabilityResponse } from '../types/reliability';
import { computeLeadHours, formatReadableDateTime } from '../utils/formatters';

interface FarmerResultCardProps {
  response: ReliabilityResponse;
  t: LanguageStrings;
}

export function FarmerResultCard({ response, t }: FarmerResultCardProps) {
  const copy = t.states[response.state];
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
      <p className="question-label">{t.question}</p>

      <span className={`state-pill state-pill--${response.state}`} data-testid="farmer-state-pill">
        <StateIcon size={20} aria-hidden="true" />
        {copy.badgeLabel} ({response.state})
      </span>

      <h2 className="result-headline">{copy.headline}</h2>

      <p>{copy.explanation}</p>

      <div className="next-step-box">{copy.nextStep}</div>

      {response.reason_codes.length > 0 && (
        <div>
          <strong style={{ fontSize: '0.95rem' }}>{t.whyStatus}</strong>
          <ul className="reason-plain-list">
            {response.reason_codes.map((code) => (
              <li key={code}>{t.reasons[code] ?? code}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="window-box">
        <strong style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <Calendar size={17} aria-hidden="true" /> {t.windowTitle}
        </strong>
        <span>
          <strong>{t.issuedLabel}</strong> {formatReadableDateTime(response.issue_time)}
        </span>
        <span>
          <strong>{t.validUntilLabel}</strong> {formatReadableDateTime(response.valid_time)}
          {leadHours !== null ? ` (+${leadHours} ${t.hoursAheadSuffix})` : ''}
        </span>
        <span className="muted-note">{t.multiDayUnavailable}</span>
      </div>

      <p className="muted-note">
        <strong>{t.importantLabel}</strong> {t.reliabilityDifference}
      </p>

      <div className="imd-box">
        {t.imdPrefix}{' '}
        <a href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer">
          {t.imdName}
        </a>{' '}
        {t.imdSuffix}
      </div>
    </article>
  );
}
