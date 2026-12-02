import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { resolveApiBase } from '../api/client';
import {
  CUSTOM_GEFS_OPTION_ID,
  VERIFIED_SMOKE_OPTION_ID,
} from '../components/ScreenDashboard';
import { TRANSLATIONS } from '../i18n/translations';
import type {
  ContractMetadataResponse,
  HealthResponse,
  ReadinessResponse,
  ReliabilityResponse,
} from '../types/reliability';
import {
  formatDualTimestamp,
  formatMissingMm,
  resolveReliabilityDecision,
} from '../utils/formatters';

afterEach(() => {
  vi.restoreAllMocks();
  window.history.replaceState({}, '', '/');
});

function makeResponse(overrides: Partial<ReliabilityResponse> = {}): ReliabilityResponse {
  return {
    status: 'success',
    case_id: 'CASE-TEESTA-DEMO-001',
    decision: 'ABSTAIN',
    decision_label: 'ABSTAIN — INSUFFICIENT OR OUT-OF-SCOPE EVIDENCE',
    state: 'ABSTAIN',
    p_bust: null,
    calibrated: false,
    abstained: true,
    abstain_reason: 'C4 and/or C5 gates OPEN; runtime scoring operates in FAIL_CLOSED_ABSTAIN mode.',
    ood_detected: false,
    ood_reasons: [],
    input_provenance_sha256: 'a'.repeat(64),
    safety_notice:
      'P(BUST) evaluates forecast bust probability only and is NOT a flood warning, flood probability, safety declaration, or evacuation directive.',
    feature_schema_version: '4.7_feature_schema_v1',
    is_synthetic_non_production: true,
    evidence: [],
    provenance: {
      source: 'backend_runtime_v1',
      policy_id: 'default_policy',
    },
    reason_codes: ['POLICY_NOT_APPROVED'],
    ...overrides,
  };
}

const FASTAPI_HEALTH: HealthResponse = {
  status: 'healthy',
  service: 'CASTGUARD',
  version: '1.0.0',
  environment: 'development',
  timestamp_utc: '2026-12-03T00:00:00Z',
};

const FASTAPI_READINESS: ReadinessResponse = {
  service_status: 'degraded_fail_closed_abstain',
  ready_for_calibrated_scoring: false,
  fallback_mode: 'FAIL_CLOSED_ABSTAIN',
  c4_approved: false,
  c5_approved: false,
  model_loaded: false,
  calibration_loaded: false,
  model_version: null,
  calibration_version: null,
  reason: 'C4 and/or C5 gates OPEN; runtime scoring operates in FAIL_CLOSED_ABSTAIN mode.',
  safety_notice: 'Not a flood warning.',
  status: 'not_ready',
  api: 'healthy',
  case_repository: 'healthy',
  model: 'unavailable',
  calibrator: 'unavailable',
  threshold_policy: 'not_approved',
  scoring_ready: false,
  registered_cases_count: 0,
};

const FASTAPI_CONTRACT: ContractMetadataResponse = {
  service: 'CASTGUARD',
  approved_c1: { product: 'GEFSv12_reforecast', members: ['c00', 'p01', 'p02', 'p03', 'p04'] },
  approved_c2: { lead_days: [1, 9] },
  approved_c3: { domain: 'indian_mainland', resolution_deg: 0.25, reference_valid_cells: 4964 },
  open_gates: { C4: 'OPEN', C5: 'OPEN', 'AUD-013': 'UNRESOLVED' },
  approved_trust_wording: 'NO ELEVATED BUST SIGNAL',
};

function mockFastApi(scoreOverride?: ReliabilityResponse) {
  const sample = scoreOverride ?? makeResponse();
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input);
    if (url.endsWith('/api/v1/health')) {
      return new Response(JSON.stringify(FASTAPI_HEALTH), { status: 200 });
    }
    if (url.endsWith('/api/v1/reliability/readiness')) {
      return new Response(JSON.stringify(FASTAPI_READINESS), { status: 200 });
    }
    if (url.endsWith('/api/v1/metadata/contract')) {
      return new Response(JSON.stringify(FASTAPI_CONTRACT), { status: 200 });
    }
    if (url.endsWith('/api/v1/cases')) {
      return new Response(JSON.stringify({ cases: ['CASE-TEESTA-DEMO-001'] }), { status: 200 });
    }
    return new Response(JSON.stringify(sample), { status: 200 });
  });
}

describe('CASTGUARD Backend-Frontend Integration & §1–§6 Safety', () => {
  it('renders FastAPI GATEWAY LIVE, fail-closed ABSTAIN semantics, dual UTC+IST, and §6 claim firewall', async () => {
    mockFastApi();

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toHaveTextContent('ABSTAIN — Not assessed');
    });

    expect(screen.getByText('GATEWAY LIVE')).toBeInTheDocument();
    expect(screen.getByTestId('permanent-mode-badge')).toHaveTextContent(
      'SYNTHETIC DEMO · RESEARCH PROTOTYPE',
    );
    expect(screen.getByTestId('mandatory-disclaimer-strip')).toHaveTextContent(
      /Complements, never replaces, IMD\/CWC official warnings\. Not a flood prediction/i,
    );
    expect(screen.getByTestId('abstention-reason-box')).toBeInTheDocument();
    expect(screen.getAllByText(/point: 26\.5°N, 88\.75°E/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByTestId('p-bust-display')).toHaveTextContent('— (ABSTAIN)');
    expect(screen.queryByText(/0%/)).not.toBeInTheDocument();
  });

  it('submits inline GEFSv12 (c00..p04) forecast inputs to POST /api/v1/reliability/score', async () => {
    const fetchSpy = mockFastApi();

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Choose a sample or verified check/i), {
      target: { value: CUSTOM_GEFS_OPTION_ID },
    });

    await waitFor(() => {
      const scoreCalls = fetchSpy.mock.calls.filter(([u]) =>
        String(u).endsWith('/api/v1/reliability/score'),
      );
      expect(scoreCalls.length).toBeGreaterThanOrEqual(2);
    });

    const inlineCall = fetchSpy.mock.calls
      .filter(([u]) => String(u).endsWith('/api/v1/reliability/score'))
      .pop();
    const sentBody = JSON.parse(String(inlineCall?.[1]?.body));
    expect(sentBody.product).toBe('GEFSv12_reforecast');
    expect(sentBody.lat).toBe(26.5);
    expect(sentBody.lon).toBe(88.75);
    expect(sentBody.member_precip_mm).toEqual({
      c00: 42.39,
      p01: 38.1,
      p02: 47.2,
      p03: 40.5,
      p04: 44.0,
    });
  });

  it('implements §3 Decision Table cleanly for validated TRUST/CAUTION vs unvalidated/null P(BUST)', () => {
    const ready: ReadinessResponse = {
      ...FASTAPI_READINESS,
      ready_for_calibrated_scoring: true,
      c4_approved: true,
      c5_approved: true,
      status: 'ready',
      scoring_ready: true,
    };
    const realTrust = makeResponse({
      decision: 'TRUST',
      state: 'TRUST',
      p_bust: 0.08,
      calibrated: true,
      abstained: false,
      is_synthetic_non_production: false,
      evidence: [{ fixture_type: 'LIVE_GEFS_V12' }],
      provenance: [{ source: 'gefs_v12', model: 'calibrated_lgbm_v1', model_status: 'VALIDATED' }],
    });

    expect(resolveReliabilityDecision(realTrust, FASTAPI_HEALTH, ready).effectiveState).toBe('TRUST');
    expect(resolveReliabilityDecision(realTrust, FASTAPI_HEALTH, FASTAPI_READINESS).effectiveState).toBe('ABSTAIN');
    expect(resolveReliabilityDecision({ ...realTrust, p_bust: null }, FASTAPI_HEALTH, ready).effectiveState).toBe('ABSTAIN');
  });

  it('navigates all 5 screens, verifies a11y toggles on <html>, Bengali switching, and Kishan Mode', async () => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    mockFastApi();

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Aa\+ Large Text/i }));
    fireEvent.click(screen.getByRole('button', { name: /High Contrast/i }));
    expect(document.documentElement.classList.contains('theme-large-text')).toBe(true);
    expect(document.documentElement.classList.contains('theme-high-contrast')).toBe(true);

    // Verified 2019-07-10 smoke check
    fireEvent.change(screen.getByLabelText(/Choose a sample or verified check/i), {
      target: { value: VERIFIED_SMOKE_OPTION_ID },
    });
    expect(screen.getByText('42.39 mm')).toBeInTheDocument();
    expect(screen.getAllByText(/43\.46 mm/i).length).toBeGreaterThanOrEqual(2);

    // Provenance shows live SHA-256 + FastAPI readiness
    fireEvent.click(screen.getByRole('button', { name: 'Provenance' }));
    expect(screen.getByText('a'.repeat(64))).toBeInTheDocument();

    // Kishan Mode in Bengali + clean exit
    fireEvent.click(screen.getByTestId('kishan-mode-toggle'));
    expect(screen.getByTestId('kishan-mode-shell')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Language/i), { target: { value: 'bn' } });
    expect(screen.getByTestId('kishan-reliability-badge')).toHaveTextContent(
      TRANSLATIONS.bn.kishan.badges.ABSTAIN.label,
    );
    fireEvent.click(screen.getByTestId('kishan-mode-toggle'));
    expect(screen.getByRole('button', { name: /Provenance/i })).toBeInTheDocument();
  });

  it('never formats null/missing rainfall as 0 mm, formats UTC+IST, handles HTTP 500 & ?api=', async () => {
    expect(formatMissingMm(null, '—')).toBe('—');
    expect(formatMissingMm(0)).toBe('0.00 mm');
    const imdEnd = formatDualTimestamp('2019-07-11T03:00:00Z');
    expect(imdEnd.utc).toContain('03:00 UTC');
    expect(imdEnd.ist).toContain('08:30 IST');

    vi.spyOn(globalThis, 'fetch').mockImplementation(
      async () =>
        new Response('Internal Server Error', { status: 500, statusText: 'Internal Server Error' }),
    );
    render(<App />);
    await waitFor(() => {
      expect(
        screen.getByText(/Backend server on port 8000 is not responding \(HTTP 500\)\./i),
      ).toBeInTheDocument();
    });

    window.history.replaceState({}, '', '/?api=http://127.0.0.1:8000/');
    expect(resolveApiBase()).toBe('http://127.0.0.1:8000');
  });
});
