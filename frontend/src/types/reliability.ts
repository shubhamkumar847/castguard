export type ReliabilityState = 'TRUST' | 'CAUTION' | 'ABSTAIN';

export type AppScreen = 'dashboard' | 'history' | 'provenance' | 'methodology' | 'research';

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

export interface InlineForecastInput {
  product: 'GEFSv12_reforecast';
  issue_time_utc: string;
  lead_day: number;
  lat: number;
  lon: number;
  feature_available_utc: string;
  member_precip_mm: {
    c00: number;
    p01: number;
    p02: number;
    p03: number;
    p04: number;
  };
  extra_metadata_keys?: string[];
}

export interface ReliabilityResponse {
  // Canonical FastAPI backend (backend/app) fields
  decision?: ReliabilityState;
  decision_label?: string;
  calibrated?: boolean;
  ood_detected?: boolean;
  ood_reasons?: string[];
  model_version?: string | null;
  calibration_version?: string | null;
  input_provenance_sha256?: string;
  abstain_reason?: string | null;
  safety_notice?: string;
  correlation_id?: string | null;
  status?: string;
  decision_timestamp_utc?: string | null;
  is_synthetic_non_production?: boolean;
  feature_schema_version?: string;
  explanation?: string | null;
  limitations?: string[];

  // Shared core & backward-compatible fields
  prediction_id?: string;
  case_id?: string | null;
  issue_time?: string;
  valid_time?: string;
  variable?: string;
  location?: GeoLocation;
  state: ReliabilityState;
  p_bust: number | null;
  abstained: boolean;
  advisory_only?: boolean;
  evidence: EvidenceItem[];
  provenance: ProvenanceItem[] | Record<string, unknown>;
  reason_codes: string[];
}

export interface HealthResponse {
  status: string;
  service?: string;
  version?: string;
  environment?: string;
  timestamp_utc?: string;
  // Legacy synthetic mode telemetry fields (optional)
  mode?: string;
  model_training?: string;
  live_ingestion?: string;
}

export interface ReadinessResponse {
  service_status: string;
  ready_for_calibrated_scoring: boolean;
  fallback_mode: string;
  c4_approved: boolean;
  c5_approved: boolean;
  model_loaded: boolean;
  calibration_loaded: boolean;
  model_version: string | null;
  calibration_version: string | null;
  reason: string;
  safety_notice: string;
  status: 'ready' | 'not_ready';
  api: string;
  case_repository: string;
  model: string;
  calibrator: string;
  threshold_policy: string;
  scoring_ready: boolean;
  registered_cases_count: number;
}

export interface ContractMetadataResponse {
  service: string;
  approved_c1: Record<string, unknown>;
  approved_c2: Record<string, unknown>;
  approved_c3: Record<string, unknown>;
  open_gates: Record<string, string>;
  approved_trust_wording: string;
  safety_notice?: string;
}

export interface CasesResponse {
  cases: string[];
  count?: number;
  source?: string;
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
  abstainReasonDetail?: string | null;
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
