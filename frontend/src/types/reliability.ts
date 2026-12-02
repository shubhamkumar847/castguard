export type ReliabilityState = 'TRUST' | 'CAUTION' | 'ABSTAIN';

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
