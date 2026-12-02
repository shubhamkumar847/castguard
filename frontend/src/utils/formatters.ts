import type {
  EffectiveDecision,
  HealthResponse,
  ReliabilityResponse,
  ReliabilityState,
} from '../types/reliability';

export function computeLeadHours(issueTime: string, validTime: string): number | null {
  const issueMs = Date.parse(issueTime);
  const validMs = Date.parse(validTime);
  if (Number.isNaN(issueMs) || Number.isNaN(validMs)) {
    return null;
  }
  return Math.round((validMs - issueMs) / (1000 * 60 * 60));
}

export function formatDualTimestamp(iso: string): { utc: string; ist: string } {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return { utc: iso, ist: iso };
  }

  const fmtOpts = (tz: string): Intl.DateTimeFormatOptions => ({
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    timeZone: tz,
  });

  const utc = `${date.toLocaleString('en-GB', fmtOpts('UTC'))} UTC`;
  const ist = `${date.toLocaleString('en-GB', fmtOpts('Asia/Kolkata'))} IST`;
  return { utc, ist };
}

export function formatSimpleIstTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return (
    date.toLocaleString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
      timeZone: 'Asia/Kolkata',
    }) + ' IST'
  );
}

export function formatPointLabel(lat?: number | null, lon?: number | null): string {
  if (typeof lat !== 'number' || typeof lon !== 'number') {
    return 'point: 26.5°N, 88.75°E';
  }
  const latStr = `${Math.abs(lat)}°${lat >= 0 ? 'N' : 'S'}`;
  const lonStr = `${Math.abs(lon)}°${lon >= 0 ? 'E' : 'W'}`;
  return `point: ${latStr}, ${lonStr}`;
}

export function formatMissingMm(val: number | null | undefined, missingLabel = '—'): string {
  if (val === null || val === undefined || Number.isNaN(val)) {
    return missingLabel;
  }
  return `${val.toFixed(2)} mm`;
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

export function isValidatedModelResponse(
  response: ReliabilityResponse,
  health: HealthResponse | null,
): boolean {
  if (health?.mode === 'synthetic_replay_only' || health?.model_training === 'NOT_AUTHORIZED') {
    return false;
  }
  if (extractFixtureType(response) === 'SYNTHETIC_REPLAY_ONLY') {
    return false;
  }
  const notTrained = response.provenance.some(
    (p) => p.model_status === 'NOT_A_TRAINED_MODEL' || p.source === 'synthetic_fixture',
  );
  return !notTrained;
}

/**
 * §3 Reliability Badge Decision Table + §6 Claim Firewall:
 * Synthetic mode / null p_bust / unvalidated model MUST resolve to ABSTAIN
 * with an explicit reason — never a confident CAUTION/TRUST with no model behind it.
 */
export function resolveReliabilityDecision(
  response: ReliabilityResponse,
  health: HealthResponse | null,
): EffectiveDecision {
  const rawBackendState: ReliabilityState = response.state;
  const fixture = extractFixtureType(response);
  const isSynthetic =
    fixture === 'SYNTHETIC_REPLAY_ONLY' || health?.mode === 'synthetic_replay_only';
  const isValidatedModel = isValidatedModelResponse(response, health);

  if (response.abstained || rawBackendState === 'ABSTAIN') {
    return {
      effectiveState: 'ABSTAIN',
      rawBackendState,
      isSynthetic,
      isValidatedModel,
      wasOverriddenToAbstain: false,
      reasonKey: isSynthetic ? 'SYNTHETIC_DEMO_UNVALIDATED' : 'ABSTAIN_BACKEND',
      pBustDisplay: '— (ABSTAIN)',
    };
  }

  if (isSynthetic) {
    return {
      effectiveState: 'ABSTAIN',
      rawBackendState,
      isSynthetic: true,
      isValidatedModel: false,
      wasOverriddenToAbstain: true,
      reasonKey: 'SYNTHETIC_DEMO_UNVALIDATED',
      pBustDisplay: '— (ABSTAIN)',
    };
  }

  if (!isValidatedModel || response.p_bust === null) {
    return {
      effectiveState: 'ABSTAIN',
      rawBackendState,
      isSynthetic: false,
      isValidatedModel: false,
      wasOverriddenToAbstain: true,
      reasonKey: 'NO_VALIDATED_MODEL',
      pBustDisplay: '— (ABSTAIN)',
    };
  }

  return {
    effectiveState: rawBackendState,
    rawBackendState,
    isSynthetic: false,
    isValidatedModel: true,
    wasOverriddenToAbstain: false,
    reasonKey: rawBackendState === 'CAUTION' ? 'CAUTION_VALIDATED' : 'TRUST_VALIDATED',
    pBustDisplay: response.p_bust.toFixed(2),
  };
}

export function formatExpertPBust(response: ReliabilityResponse): string {
  if (response.state === 'ABSTAIN' || response.abstained || response.p_bust === null) {
    return '— (withheld — no validated P(BUST) model; ABSTAIN)';
  }
  return `${response.p_bust}`;
}
