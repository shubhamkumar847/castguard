import type { ReliabilityResponse, ReliabilityState } from '../types/reliability';

export interface FarmerStateCopy {
  state: ReliabilityState;
  badgeLabel: string;
  headline: string;
  explanation: string;
  nextStep: string;
}

export const FARMER_STATE_COPY: Record<ReliabilityState, FarmerStateCopy> = {
  TRUST: {
    state: 'TRUST',
    badgeLabel: 'Consistent in this check',
    headline: 'This forecast looks consistent in our check',
    explanation:
      'Available forecast signals agree with each other in this check. This does not guarantee exact weather outcomes.',
    nextStep:
      'You can use the forecast for routine field planning, while still checking official IMD weather updates.',
  },
  CAUTION: {
    state: 'CAUTION',
    badgeLabel: 'Use with extra caution',
    headline: 'Use this forecast with extra caution',
    explanation:
      'Forecast signals disagree more than usual for this window, so weather outcomes may differ from the forecast.',
    nextStep:
      'Wait for the next forecast update or verify with another trusted source before major field work (such as spraying, irrigation, or harvesting).',
  },
  ABSTAIN: {
    state: 'ABSTAIN',
    badgeLabel: 'Cannot assess reliably',
    headline: 'We can’t assess this forecast reliably with the information available.',
    explanation:
      'Required forecast information is missing or outside what this check supports. Never treat this as safe or low risk.',
    nextStep:
      'Do not rely on this check for field decisions. Follow official IMD weather and flood warnings.',
  },
};

export const PLAIN_REASON_EXPLANATIONS: Record<string, string> = {
  NO_ELEVATED_SIGNAL: 'Forecast signals are within normal synthetic check limits.',
  ELEVATED_DISAGREEMENT:
    'Different forecast indicators disagree more than usual for this time window.',
  INPUT_INCOMPLETE: 'Some required forecast data was missing at issue time.',
  OUT_OF_SUPPORTED_SCOPE:
    'Conditions fall outside what this prototype check is designed to cover.',
};

export function computeLeadHours(issueTime: string, validTime: string): number | null {
  const issueMs = Date.parse(issueTime);
  const validMs = Date.parse(validTime);
  if (Number.isNaN(issueMs) || Number.isNaN(validMs)) {
    return null;
  }
  return Math.round((validMs - issueMs) / (1000 * 60 * 60));
}

export function formatReadableDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return date.toLocaleString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
    timeZone: 'UTC',
  }) + ' UTC';
}

export function formatExpertPBust(response: ReliabilityResponse): string {
  if (response.state === 'ABSTAIN' || response.abstained || response.p_bust === null) {
    return 'null (withheld — no trained probability issued)';
  }
  return `${response.p_bust}`;
}

export function extractPrimaryFeatures(
  response: ReliabilityResponse,
): Record<string, number | boolean | string | null> {
  const first = response.evidence[0];
  if (first && first.features && typeof first.features === 'object') {
    return first.features;
  }
  return {};
}

export function extractFixtureType(response: ReliabilityResponse): string {
  const first = response.evidence[0];
  if (first && typeof first.fixture_type === 'string') {
    return first.fixture_type;
  }
  return 'UNSPECIFIED';
}
