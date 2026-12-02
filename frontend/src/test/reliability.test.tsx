import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import StandaloneApp from '../StandaloneApp';
import { ReliabilityCard } from '../components/ReliabilityCard';
import { MOCKED_PREVIEW_SCENARIOS } from '../data/previewScenarios';
import type { ReliabilityResponse } from '../types/reliability';
import { computeLeadHours, formatPBust } from '../utils/formatters';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('CASTGUARD safety & reliability invariants', () => {
  it('withholds numeric P(BUST) whenever state is ABSTAIN', () => {
    const abstainScenario = MOCKED_PREVIEW_SCENARIOS.find(
      (s) => s.id === 'preview-abstain-ood',
    )!;
    const formatted = formatPBust({
      ...abstainScenario.response,
      // Even if an upstream payload accidentally included a numeric value, ABSTAIN withholds it.
      p_bust: 0.42,
    });

    expect(formatted.withheld).toBe(true);
    expect(formatted.percent).toBeNull();
    expect(formatted.display).toBe('WITHHELD (ABSTAIN)');
  });

  it('computes lead hours accurately from issue_time and valid_time', () => {
    expect(computeLeadHours('2026-01-10T00:00:00Z', '2026-01-11T00:00:00Z')).toBe(24);
  });

  it('renders ABSTAIN ReliabilityCard without numeric probability and with accessible notice', () => {
    const missingScenario = MOCKED_PREVIEW_SCENARIOS.find(
      (s) => s.id === 'preview-abstain-missing',
    )!;
    render(
      <ReliabilityCard
        response={missingScenario.response}
        providerLabel={missingScenario.provider}
        productLabel={missingScenario.product}
        forecastValueLabel={missingScenario.forecastValue}
      />,
    );

    expect(screen.getByTestId('pbust-value')).toHaveTextContent('WITHHELD (ABSTAIN)');
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument();
    expect(screen.getByText(/ABSTAIN · SCORE WITHHELD/i)).toBeInTheDocument();
  });

  it('renders live synthetic replay response from API and enforces advisory boundary', async () => {
    const sampleResponse: ReliabilityResponse = {
      prediction_id: 'replay:demo-001',
      case_id: 'demo-001',
      issue_time: '2026-01-10T00:00:00Z',
      valid_time: '2026-01-11T00:00:00Z',
      variable: 'temperature',
      location: { lat: 26.5, lon: 88.7 },
      state: 'CAUTION',
      p_bust: 0.65,
      abstained: false,
      advisory_only: true,
      evidence: [
        {
          type: 'synthetic_replay_feature',
          fixture_type: 'SYNTHETIC_REPLAY_ONLY',
          features: {
            ensemble_spread: 1.8,
            model_disagreement: 2.1,
            source_complete: true,
            ood_score: 0.12,
          },
        },
      ],
      provenance: [
        {
          source: 'synthetic_fixture',
          case_id: 'demo-001',
          model: 'deterministic_safety_demo',
          model_status: 'NOT_A_TRAINED_MODEL',
        },
      ],
      reason_codes: ['ELEVATED_DISAGREEMENT'],
    };

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/health')) {
        return new Response(
          JSON.stringify({
            status: 'ok',
            mode: 'synthetic_replay_only',
            model_training: 'NOT_AUTHORIZED',
            live_ingestion: 'NOT_AUTHORIZED',
          }),
          { status: 200 },
        );
      }
      if (url.endsWith('/api/v1/cases')) {
        return new Response(JSON.stringify({ cases: ['demo-001'] }), { status: 200 });
      }
      return new Response(JSON.stringify(sampleResponse), { status: 200 });
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('pbust-value')).toHaveTextContent('65% (0.65)');
    });

    const scoreCall = fetchSpy.mock.calls.find(([u]) =>
      String(u).endsWith('/api/v1/reliability/score'),
    );
    expect(scoreCall).toBeDefined();
    expect(JSON.parse(String(scoreCall?.[1]?.body))).toEqual({
      case_id: 'demo-001',
      expected_feature_schema_version: '1.0',
    });

    expect(screen.getByText(/DATA: SYNTHETIC_REPLAY_ONLY/i)).toBeInTheDocument();
    expect(screen.getByText(/ADVISORY ONLY:/i)).toBeInTheDocument();
    expect(screen.queryByText(/Flood Probability:/i)).not.toBeInTheDocument();
    expect(screen.getAllByText('ELEVATED_DISAGREEMENT').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Showing 1 of 1 assessments/i)).toBeInTheDocument();
  });

  it('shows offline recovery alert when backend fails and allows switching to mocked preview', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Connection refused'));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Backend Replay API Unavailable/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Use Mocked Preview/i }));

    await waitFor(() => {
      expect(screen.getAllByText('MOCKED UI PREVIEW').length).toBeGreaterThanOrEqual(1);
    });

    // Filtering to ABSTAIN narrows the multi-case table to the 2 ABSTAIN scenarios.
    fireEvent.change(screen.getByLabelText(/^Reliability State$/i), {
      target: { value: 'ABSTAIN' },
    });

    expect(screen.getByText(/Showing 2 of 5 assessments/i)).toBeInTheDocument();
    expect(screen.getByTestId('pbust-value')).toHaveTextContent('WITHHELD (ABSTAIN)');

    // Adding an incompatible lead window triggers the empty-filter recovery state.
    fireEvent.change(screen.getByLabelText(/Lead Window/i), {
      target: { value: '24' },
    });

    expect(
      screen.getByText(/No forecast reliability assessments match the selected filter combination/i),
    ).toBeInTheDocument();
  });

  it('renders independent StandaloneApp offline with interactive simulator ABSTAIN guard', () => {
    render(<StandaloneApp />);

    expect(screen.getByText(/100% OFFLINE · NO BACKEND REQUIRED/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Interactive Safety Simulator/i }));

    fireEvent.change(screen.getByLabelText(/OOD Score/i), {
      target: { value: '0.92' },
    });

    expect(screen.getByTestId('pbust-value')).toHaveTextContent('WITHHELD (ABSTAIN)');
    expect(screen.getByText('OUT_OF_SUPPORTED_SCOPE')).toBeInTheDocument();
  });

  it('surfaces structured backend error code and message from v1 API', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/health')) {
        return new Response(
          JSON.stringify({
            status: 'ok',
            mode: 'synthetic_replay_only',
            model_training: 'NOT_AUTHORIZED',
            live_ingestion: 'NOT_AUTHORIZED',
          }),
          { status: 200 },
        );
      }
      if (url.endsWith('/api/v1/cases')) {
        return new Response(JSON.stringify({ cases: ['demo-001'] }), { status: 200 });
      }
      return new Response(
        JSON.stringify({
          error: 'UNSUPPORTED_FEATURE_SCHEMA_VERSION',
          message: "Unsupported feature schema version '2.0'; expected '1.0'.",
        }),
        { status: 400 },
      );
    });

    render(<App />);

    await waitFor(() => {
      expect(
        screen.getByText(/UNSUPPORTED_FEATURE_SCHEMA_VERSION: Unsupported feature schema version/i),
      ).toBeInTheDocument();
    });
  });
});
