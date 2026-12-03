import type {
  AreaErrorV21Response,
  CasesResponse,
  ContractMetadataResponse,
  DataMlStatusResponse,
  HealthResponse,
  InlineForecastInput,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';

export function resolveApiBase(): string {
  if (typeof window !== 'undefined') {
    const rawParam = new URLSearchParams(window.location.search).get('api')?.trim();
    if (rawParam) {
      try {
        const parsed = new URL(rawParam);
        if (
          (parsed.protocol === 'http:' || parsed.protocol === 'https:') &&
          !parsed.username &&
          !parsed.password
        ) {
          return `${parsed.origin}${parsed.pathname.replace(/\/+$/, '')}`;
        }
      } catch {
        // Ignore invalid ?api= query override and fall back cleanly.
      }
    }
  }

  const envBase = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '');
  return envBase;
}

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
  const apiBase = resolveApiBase();

  try {
    const res = await fetch(`${apiBase}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });

    const text = await res.text();
    let data: Record<string, unknown> = {};
    try {
      data = text ? (JSON.parse(text) as Record<string, unknown>) : {};
    } catch {
      if (res.status >= 500) {
        throw new ApiError(
          `Backend server on port 8000 is not responding (HTTP ${res.status}).`,
          res.status,
          'BACKEND_UNREACHABLE',
        );
      }
      throw new ApiError(
        `The service returned an unexpected response (HTTP ${res.status}).`,
        res.status,
        'INVALID_RESPONSE',
      );
    }

    if (!res.ok) {
      const code =
        typeof data.code === 'string'
          ? data.code
          : typeof data.error === 'string'
            ? data.error
            : undefined;
      const msg =
        typeof data.message === 'string'
          ? data.message
          : typeof data.detail === 'string'
            ? data.detail
            : code || res.statusText;
      if (res.status >= 500 && !code && !data.message) {
        throw new ApiError(
          `Backend server on port 8000 is not responding (HTTP ${res.status}).`,
          res.status,
          'BACKEND_UNREACHABLE',
        );
      }
      throw new ApiError(code ? `${code}: ${msg}` : msg, res.status, code);
    }

    return data as unknown as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Request timed out while contacting the reliability backend.', 408, 'TIMEOUT');
    }
    throw new ApiError(
      'Unable to reach the reliability backend on port 8000. Verify START_BACKEND / uvicorn is running.',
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

export function fetchReadiness(): Promise<ReadinessResponse> {
  return requestJson<ReadinessResponse>('/api/v1/reliability/readiness');
}

export function fetchContractMetadata(): Promise<ContractMetadataResponse> {
  return requestJson<ContractMetadataResponse>('/api/v1/metadata/contract');
}

export function fetchCases(): Promise<CasesResponse> {
  return requestJson<CasesResponse>('/api/v1/cases');
}

export function scoreReliabilityCase(caseId: string): Promise<ReliabilityResponse> {
  return requestJson<ReliabilityResponse>('/api/v1/reliability/score', {
    method: 'POST',
    body: JSON.stringify({
      case_id: caseId,
      expected_feature_schema_version: '4.7_feature_schema_v1',
    }),
  });
}

export function scoreInlineForecast(payload: InlineForecastInput): Promise<ReliabilityResponse> {
  return requestJson<ReliabilityResponse>('/api/v1/reliability/score', {
    method: 'POST',
    body: JSON.stringify({
      ...payload,
      extra_metadata_keys: payload.extra_metadata_keys ?? [],
    }),
  });
}

export function fetchDataMlStatus(): Promise<DataMlStatusResponse> {
  return requestJson<DataMlStatusResponse>('/api/v1/metadata/data-ml-status');
}

export function scoreSyntheticPreview(payload: InlineForecastInput): Promise<ReliabilityResponse> {
  return requestJson<ReliabilityResponse>('/api/v1/ml/synthetic-preview', {
    method: 'POST',
    body: JSON.stringify({
      ...payload,
      extra_metadata_keys: payload.extra_metadata_keys ?? [],
    }),
  });
}

export function scoreAreaErrorV21(
  recordsByArea: Record<string, Record<string, unknown>>,
): Promise<AreaErrorV21Response> {
  return requestJson<AreaErrorV21Response>('/api/v1/ml/area-error-v21', {
    method: 'POST',
    body: JSON.stringify({
      records_by_area: recordsByArea,
      forecast_source: 'GEFSv12_retrospective_c00_00Z',
      valid_window_hours: [3, 27],
      strict_per_area_ood: false,
    }),
  });
}
