import type { ReliabilityResponse, ReliabilityState } from '../types/reliability';

export interface StateMeta {
  state: ReliabilityState;
  headline: string;
  guidance: string;
  badgeText: string;
  colorVar: string;
}

export const STATE_META: Record<ReliabilityState, StateMeta> = {
  TRUST: {
    state: 'TRUST',
    headline: 'Within Supported Reliability Envelope',
    guidance:
      'Forecast inputs are complete, within supported regime bounds, and show low ensemble disagreement. Continue normal hydrological review.',
    badgeText: 'TRUST · LOW BUST RISK',
    colorVar: 'var(--status-trust)',
  },
  CAUTION: {
    state: 'CAUTION',
    headline: 'Elevated Forecast Disagreement Detected',
    guidance:
      'Forecast spread or inter-model disagreement is elevated. Cross-check upstream gauges and secondary NWP products before relying on this guidance.',
    badgeText: 'CAUTION · REVIEW ADVISED',
    colorVar: 'var(--status-caution)',
  },
  ABSTAIN: {
    state: 'ABSTAIN',
    headline: 'Reliability Score Withheld (Abstained)',
    guidance:
      'CASTGUARD cannot issue a calibrated forecast-error probability because inputs are incomplete or outside supported scope. Do not treat abstention as low risk.',
    badgeText: 'ABSTAIN · SCORE WITHHELD',
    colorVar: 'var(--status-abstain)',
  },
};

export const REASON_CODE_DESCRIPTIONS: Record<string, string> = {
  NO_ELEVATED_SIGNAL: 'Ensemble spread, model disagreement, and regime distance are below caution thresholds.',
  ELEVATED_DISAGREEMENT: 'Ensemble spread (>= 1.5) or inter-model disagreement (>= 2.0) exceeds nominal stability bounds.',
  INPUT_INCOMPLETE: 'Required forecast or ensemble source fields are missing or marked incomplete at issue time.',
  OUT_OF_SUPPORTED_SCOPE: 'Out-of-distribution (OOD) score (>= 0.8) exceeds the supported regime envelope.',
  STALE_DATA_WARNING: 'Forecast issue time exceeds freshness window; inspect timestamps before operational use.',
};

export function computeLeadHours(issueTime: string, validTime: string): number | null {
  const issueMs = Date.parse(issueTime);
  const validMs = Date.parse(validTime);
  if (Number.isNaN(issueMs) || Number.isNaN(validMs)) {
    return null;
  }
  return Math.round((validMs - issueMs) / (1000 * 60 * 60));
}

export function formatUtcTimestamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return `${date.toISOString().replace('T', ' ').slice(0, 16)} UTC`;
}

/**
 * Enforces the CASTGUARD invariant: ABSTAIN never displays a numeric P(BUST).
 */
export function formatPBust(response: ReliabilityResponse): {
  display: string;
  withheld: boolean;
  percent: number | null;
} {
  if (
    response.state === 'ABSTAIN' ||
    response.abstained === true ||
    response.p_bust === null ||
    response.p_bust === undefined ||
    Number.isNaN(response.p_bust)
  ) {
    return { display: 'WITHHELD (ABSTAIN)', withheld: true, percent: null };
  }

  const clamped = Math.max(0, Math.min(1, response.p_bust));
  const percent = Math.round(clamped * 100);
  return {
    display: `${percent}% (${clamped.toFixed(2)})`,
    withheld: false,
    percent,
  };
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
