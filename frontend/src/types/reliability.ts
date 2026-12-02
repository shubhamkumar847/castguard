export type ReliabilityState = 'TRUST' | 'CAUTION' | 'ABSTAIN';

export type AppScreen = 'dashboard' | 'history' | 'provenance' | 'methodology' | 'research';

export type UserAudienceMode = 'officer' | 'hydrologist';

export interface GeoLocation {
  lat: number;
  lon: number;
}

export interface EvidenceItem {
  type?: string;
  fixture_type?: string;
  features?: Record<string, number | boolean | string | null>;
  [key: string]: unknown;
}

export interface ProvenanceItem {
  source?: string;
  case_id?: string;
  model?: string;
  model_status?: string;
  note?: string;
  [key: string]: unknown;
}

export interface ReliabilityResponse {
  prediction_id: string;
  case_id: string;
  issue_time: string;
  valid_time: string;
  variable: string;
  location: GeoLocation;
  state: ReliabilityState;
  p_bust: number | null;
  abstained: boolean;
  advisory_only: true;
  evidence: EvidenceItem[];
  provenance: ProvenanceItem[];
  reason_codes: string[];
}

export interface HealthResponse {
  status: string;
  mode: string;
  model_training: string;
  live_ingestion: string;
}

export interface CasesResponse {
  cases: string[];
}

export interface EffectiveDecision {
  effectiveState: ReliabilityState;
  rawBackendState: ReliabilityState;
  isSynthetic: boolean;
  isValidatedModel: boolean;
  wasOverriddenToAbstain: boolean;
  reasonKey:
    | 'SYNTHETIC_DEMO_UNVALIDATED'
    | 'NO_VALIDATED_MODEL'
    | 'TRUST_VALIDATED'
    | 'CAUTION_VALIDATED'
    | 'ABSTAIN_BACKEND';
  pBustDisplay: string;
}

export interface CaseHistoryRow {
  id: string;
  dateUtc: string;
  windowSummary: string;
  forecastMm: number | null;
  observedMm: number | null;
  signedErrorMm: number | null;
  signal: ReliabilityState;
  signalNote: string;
  sourceLabel: string;
  recordKind: 'SYNTHETIC_REPLAY' | 'REAL_VERIFIED_RETROSPECTIVE';
}
