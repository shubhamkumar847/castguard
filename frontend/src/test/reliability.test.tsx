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
  approved_trust_wording: 'No elevated bust signal',
};

const MOCK_25_SUBBASINS = [
  { area_id: 'hybas_l7_4070912240', hybas_id: 4070912240, hydrobasins_level: 7, region_group: 'Teesta_L7', area_label: 'Teesta basin (Sikkim-North Bengal, HydroBASINS L7)' },
  ...Array.from({ length: 24 }, (_, idx) => ({
    area_id: `hybas_l6_${4060800000 + idx}`,
    hybas_id: 4060800000 + idx,
    hydrobasins_level: 6,
    region_group: idx < 8 ? 'Brahmaputra' : idx < 11 ? 'Barak_Meghna' : idx < 18 ? 'Lower_Ganga' : 'Eastern_Plateau_Coastal',
    area_label: `Sub-basin ${idx + 2}`,
  })),
];

function mockFastApi(scoreOverride?: ReliabilityResponse) {
  const sample = scoreOverride ?? makeResponse();
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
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
    if (url.endsWith('/api/v1/metadata/data-ml-status')) {
      return new Response(
        JSON.stringify({
          status: 'connected',
          governance: {
            c4_status: 'OPEN',
            c5_status: 'OPEN',
            model_training_status: 'NOT_AUTHORIZED',
            production_p_bust_mode: 'FAIL_CLOSED_ABSTAIN',
          },
          data_layer: {
            dataset_v1_report_path: 'data/DATASET_V1_COVERAGE_REPORT.json',
            provenance_manifest_path: 'data/PROVENANCE_MANIFEST.json',
            included_clean_cases: 1220,
            area_v2_scripts_present: true,
            area_v2_subbasin_count: 25,
            area_v2_subbasins: MOCK_25_SUBBASINS,
          },
          exploratory_ml_v1: {
            report_path: 'data/EXPLORATORY_MODEL_V1_REPORT.json',
            test_lgbm_mae_mm: 9.6361,
            test_global_median_mae_mm: 16.8945,
            integrated_into_synthetic_api: false,
            bust_threshold_defined: false,
          },
          exploratory_ml_v2_1: {
            inference_module: 'scripts/infer_exploratory_area_v2.py',
            endpoint: '/api/v1/ml/area-error-v21',
            model_relative_path: 'model_artifacts/exploratory_lgbm_area_abs_error_v2_1.pkl',
            model_artifact_present: false,
            model_sha256: null,
            research_only: true,
            emits_p_bust: false,
          },
          phase5_synthetic_ml: {
            bundle_dir: 'data/reports/phase5_synthetic_validation/bundle_v0_1_0_synth',
            endpoint: '/api/v1/ml/synthetic-preview',
            bundle_verified: true,
            model_version: '5.4_lightgbm_trainer_v1',
            calibrator_version: '5.5_calibrator_v1',
            bundle_sha256: 'b'.repeat(64),
            is_synthetic_non_production: true,
          },
        }),
        { status: 200 },
      );
    }
    if (url.endsWith('/api/v1/ml/synthetic-preview')) {
      return new Response(
        JSON.stringify(
          makeResponse({
            decision: 'TRUST',
            state: 'TRUST',
            p_bust: 0.14,
            abstained: false,
            calibrated: true,
            is_synthetic_non_production: true,
          }),
        ),
        { status: 200 },
      );
    }
    if (url.endsWith('/api/v1/ml/area-error-v21')) {
      const parsedBody = JSON.parse(String(init?.body ?? '{}')) as {
        records_by_area?: Record<string, unknown>;
      };
      const preds = Object.fromEntries(
        Object.keys(parsedBody.records_by_area ?? {}).map((aid) => [
          aid,
          {
            area_id: aid,
            status: 'ABSTAIN',
            reason_codes: ['LOCAL_MODEL_ARTIFACT_NOT_PRESENT'],
            estimated_abs_error_mm: null,
            p_bust: null,
          },
        ]),
      );
      return new Response(
        JSON.stringify({
          metadata: { research_only: true, model_artifact_present: false },
          snapshot_status: 'ABSTAIN',
          snapshot_reason_codes: ['LOCAL_MODEL_ARTIFACT_NOT_PRESENT'],
          predictions: preds,
          p_bust: null,
        }),
        { status: 200 },
      );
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

    // 25 HydroBASINS sub-basin selection directly from Quick Check dropdown
    await waitFor(() => {
      expect(screen.getByRole('option', { name: /1\. Teesta_L7/i })).toBeInTheDocument();
    });
    fireEvent.change(screen.getByLabelText(/Choose a sample or verified check/i), {
      target: { value: 'area-basin:hybas_l7_4070912240' },
    });
    await waitFor(() => {
      expect(screen.getByText(/HYBAS_ID: 4070912240/i)).toBeInTheDocument();
      expect(screen.getByText(/25 sub-basins validated/i)).toBeInTheDocument();
    });

    // Dataset Status (Scientific Version) & Test ML Layers live bridge across all 25 locations
    fireEvent.click(screen.getByRole('button', { name: 'Scientific Version' }));
    await waitFor(() => {
      expect(screen.getByText(/1220 clean JJAS days/i)).toBeInTheDocument();
      expect(screen.getByText(/All 25 HydroBASINS Sub-Basins/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole('button', { name: /Test ML Layers/i }));
    await waitFor(() => {
      expect(screen.getByText(/locations=25/i)).toBeInTheDocument();
      expect(screen.getByText(/LOCAL_MODEL_ARTIFACT_NOT_PRESENT/i)).toBeInTheDocument();
      expect(screen.getByText(/calibrated P\(BUST\)=0\.14/i)).toBeInTheDocument();
    });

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

  it('offers Custom Rain Check, Past Rain, and all 25 sub-basins inside Kishan Mode', async () => {
    mockFastApi();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByTestId('kishan-mode-toggle'));
    const kishanSelect = await screen.findByLabelText(/Choose a check/i);

    await waitFor(() => {
      expect(kishanSelect.querySelectorAll('option').length).toBeGreaterThanOrEqual(28);
      expect(
        screen.getByTestId('kishan-25-locations-picker').querySelectorAll('button').length,
      ).toBe(25);
    });

    // Switch to Custom Rain Check inside Kishan Mode
    fireEvent.change(kishanSelect, { target: { value: CUSTOM_GEFS_OPTION_ID } });
    expect(await screen.findByLabelText(/c00 mm/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/42\.4 mm/i)).toBeInTheDocument();
    });

    // Switch to a HydroBASINS sub-basin option inside Kishan Mode when model OK is returned
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.endsWith('/api/v1/ml/area-error-v21')) {
        const parsedBody = JSON.parse(String(init?.body ?? '{}')) as {
          records_by_area?: Record<string, unknown>;
        };
        const preds = Object.fromEntries(
          Object.keys(parsedBody.records_by_area ?? {}).map((aid) => [
            aid,
            {
              area_id: aid,
              status: 'OK',
              reason_codes: [],
              estimated_abs_error_mm: 13.54,
              conformal_80_interval_mm: [2.8, 32.0],
              conformal_90_interval_mm: [1.9, 34.3],
              p_bust: null,
            },
          ]),
        );
        return new Response(
          JSON.stringify({
            metadata: { research_only: true, model_artifact_present: true },
            snapshot_status: 'OK',
            snapshot_reason_codes: [],
            predictions: preds,
            p_bust: null,
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify(makeResponse()), { status: 200 });
    });

    fireEvent.change(kishanSelect, { target: { value: 'area-basin:hybas_l7_4070912240' } });
    await waitFor(() => {
      expect(screen.getByTestId('kishan-reliability-badge')).toHaveTextContent(/±13\.5 mm/i);
      expect(screen.getByText(/±13\.54 mm/i)).toBeInTheDocument();
      expect(screen.getByText(/80%: 2\.8–32\.0 mm/i)).toBeInTheDocument();
    });
  });
});
