import type { CasesResponse, HealthResponse, ReliabilityResponse } from '../types/reliability';

const ENV_API_BASE =
  typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL
    ? import.meta.env.VITE_API_BASE_URL
    : '';
const DEFAULT_FILE_ORIGIN =
  typeof window !== 'undefined' && window.location.protocol === 'file:'
    ? 'http://127.0.0.1:8000'
    : '';
const API_BASE = (ENV_API_BASE || DEFAULT_FILE_ORIGIN).replace(/\/$/, '');

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), 8000);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });

    const text = await res.text();
    const data = text ? (JSON.parse(text) as Record<string, unknown>) : {};

    if (!res.ok) {
      const code = typeof data.error === 'string' ? data.error : undefined;
      const msg =
        typeof data.message === 'string'
          ? data.message
          : typeof data.detail === 'string'
            ? data.detail
            : code || res.statusText;
      throw new ApiError(code ? `${code}: ${msg}` : msg, res.status, code);
    }

    return data as unknown as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Request timed out waiting for CASTGUARD API.', 408, 'TIMEOUT');
    }
    throw new ApiError(
      err instanceof Error ? err.message : 'Unable to reach CASTGUARD backend API.',
      0,
      'NETWORK_ERROR',
    );
  } finally {
    window.clearTimeout(timer);
  }
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/v1/health');
}

export function fetchCases(): Promise<CasesResponse> {
  return requestJson<CasesResponse>('/api/v1/cases');
}

export async function scoreReliabilityCase(caseId: string): Promise<ReliabilityResponse> {
  const response = await requestJson<ReliabilityResponse>('/api/v1/reliability/score', {
    method: 'POST',
    body: JSON.stringify({
      case_id: caseId,
      expected_feature_schema_version: '1.0',
    }),
  });

  // Defensive client-side enforcement of the ABSTAIN probability invariant.
  if (response.state === 'ABSTAIN') {
    return {
      ...response,
      p_bust: null,
      abstained: true,
    };
  }
  return response;
}
