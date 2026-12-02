import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { resolveApiBase } from '../api/client';
import { FarmerResultCard } from '../components/FarmerResultCard';
import { TRANSLATIONS } from '../i18n/translations';
import type { ReliabilityResponse } from '../types/reliability';
import { formatExpertPBust } from '../utils/formatters';

afterEach(() => {
  vi.restoreAllMocks();
  window.history.replaceState({}, '', '/');
});

function makeResponse(overrides: Partial<ReliabilityResponse> = {}): ReliabilityResponse {
  return {
    prediction_id: 'replay:demo-001',
    case_id: 'demo-001',
    issue_time: '2026-01-10T00:00:00Z',
    valid_time: '2026-01-11T00:00:00Z',
    variable: 'temperature',
    location: { lat: 26.5, lon: 88.7 },
    state: 'CAUTION',
    p_bust: null,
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
        note: 'Deterministic synthetic replay demo values; not trained-model probabilities.',
      },
    ],
    reason_codes: ['ELEVATED_DISAGREEMENT'],
    ...overrides,
  };
}

describe('CASTGUARD Farmer-First UI & Safety Invariants', () => {
  it('renders plain-language Farmer View for synthetic CAUTION with null p_bust and switches en/hi/bn/ne', async () => {
    const sample = makeResponse({ state: 'CAUTION', p_bust: null });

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
      return new Response(JSON.stringify(sample), { status: 200 });
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('farmer-state-pill')).toHaveTextContent(
        'Use with extra caution (CAUTION)',
      );
    });

    expect(
      screen.getByText(/Can I rely on this forecast enough to make a decision for my field\?/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Synthetic demo replay only/i)).toBeInTheDocument();
    expect(screen.getByText(/India Meteorological Department \(IMD\)/i)).toBeInTheDocument();
    expect(screen.queryByTestId('draft-translation-notice')).not.toBeInTheDocument();

    // Never turn null p_bust into a percentage or 0% in Farmer View.
    expect(screen.queryByText(/0%/)).not.toBeInTheDocument();
    expect(screen.queryByText(/65%/)).not.toBeInTheDocument();

    // Expert details disclosure starts collapsed by default.
    const details = document.querySelector('details.expert-disclosure');
    expect(details).not.toBeNull();
    expect(details).not.toHaveAttribute('open');
    expect(screen.getByTestId('expert-pbust-value')).toHaveTextContent('null');

    // Switch through Hindi, Bengali, and Nepali and verify draft review banner + localized text.
    const langSelect = screen.getByLabelText(/Language/i) as HTMLSelectElement;
    expect(langSelect.value).toBe('en');

    fireEvent.change(langSelect, { target: { value: 'hi' } });
    expect(screen.getByTestId('draft-translation-notice')).toBeInTheDocument();
    expect(screen.getByTestId('farmer-state-pill')).toHaveTextContent(
      TRANSLATIONS.hi.states.CAUTION.badgeLabel,
    );
    expect(screen.queryByText(/0%/)).not.toBeInTheDocument();

    fireEvent.change(langSelect, { target: { value: 'bn' } });
    expect(screen.getByTestId('draft-translation-notice')).toBeInTheDocument();
    expect(screen.getByTestId('farmer-state-pill')).toHaveTextContent(
      TRANSLATIONS.bn.states.CAUTION.badgeLabel,
    );

    fireEvent.change(langSelect, { target: { value: 'ne' } });
    expect(screen.getByTestId('draft-translation-notice')).toBeInTheDocument();
    expect(screen.getByTestId('farmer-state-pill')).toHaveTextContent(
      TRANSLATIONS.ne.states.CAUTION.badgeLabel,
    );

    fireEvent.change(langSelect, { target: { value: 'en' } });
    expect(screen.queryByTestId('draft-translation-notice')).not.toBeInTheDocument();

    const scoreCall = fetchSpy.mock.calls.find(([u]) =>
      String(u).endsWith('/api/v1/reliability/score'),
    );
    expect(JSON.parse(String(scoreCall?.[1]?.body))).toEqual({
      case_id: 'demo-001',
      expected_feature_schema_version: '1.0',
    });
  });

  it('renders plain-language ABSTAIN copy and enforces null p_bust invariant', () => {
    const abstain = makeResponse({
      state: 'ABSTAIN',
      p_bust: null,
      abstained: true,
      reason_codes: ['INPUT_INCOMPLETE'],
    });

    render(<FarmerResultCard response={abstain} t={TRANSLATIONS.en} />);

    expect(screen.getByTestId('farmer-state-pill')).toHaveTextContent(
      'Cannot assess reliably (ABSTAIN)',
    );
    expect(
      screen.getByText(/We can’t assess this forecast reliably with the information available\./i),
    ).toBeInTheDocument();
    expect(
      formatExpertPBust({ ...abstain, p_bust: 0.5, abstained: true }),
    ).toContain('null');
  });

  it('renders plain-language TRUST copy', () => {
    const trust = makeResponse({
      state: 'TRUST',
      p_bust: null,
      reason_codes: ['NO_ELEVATED_SIGNAL'],
    });
    render(<FarmerResultCard response={trust} t={TRANSLATIONS.en} />);
    expect(screen.getByTestId('farmer-state-pill')).toHaveTextContent(
      'Consistent in this check (TRUST)',
    );
  });

  it('shows truthful connection error without substituting fake offline data and supports retry', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Connection refused'));

    render(<App />);

    await waitFor(() => {
      expect(
        screen.getByText(/Could not reach the forecast reliability service\./i),
      ).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /Try Again/i })).toBeInTheDocument();
    expect(screen.queryByTestId('farmer-state-pill')).not.toBeInTheDocument();
  });

  it('displays structured backend error codes and handles empty cases list', async () => {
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
        return new Response(JSON.stringify({ cases: [] }), { status: 200 });
      }
      return new Response('{}', { status: 404 });
    });

    render(<App />);

    await waitFor(() => {
      expect(
        screen.getByText(/No replay cases are available from the backend service right now\./i),
      ).toBeInTheDocument();
    });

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

    fireEvent.click(screen.getByRole('button', { name: /Check Again/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/UNSUPPORTED_FEATURE_SCHEMA_VERSION: Unsupported feature schema version/i),
      ).toBeInTheDocument();
    });
  });

  it('validates ?api= query override safely', () => {
    window.history.replaceState({}, '', '/?api=http://127.0.0.1:8000/');
    expect(resolveApiBase()).toBe('http://127.0.0.1:8000');

    window.history.replaceState({}, '', '/?api=http://user:pass@127.0.0.1:8000');
    expect(resolveApiBase()).toBe('');
  });

  it('reports friendly port-8000 error on HTTP 500 Vite proxy failures', async () => {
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
  });

  it('opens Scientific Version from footer with backend + dataset v1 + exploratory ML artifacts and returns cleanly', async () => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const sample = makeResponse({ state: 'CAUTION', p_bust: null });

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
        return new Response(JSON.stringify({ cases: ['demo-001', 'demo-002'] }), { status: 200 });
      }
      return new Response(JSON.stringify(sample), { status: 200 });
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('farmer-state-pill')).toBeInTheDocument();
    });

    const footerBtn = screen.getByRole('button', { name: 'Scientific Version' });
    fireEvent.click(footerBtn);

    expect(
      screen.getByText(/SCIENTIFIC VERSION · BACKEND \+ DATA \+ EXPLORATORY ML/i),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/26\.5°N, 88\.75°E/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/1220 clean/i)).toBeInTheDocument();
    expect(screen.getByText('9.6361')).toBeInTheDocument();
    expect(screen.getByText(/\+8\.89 mm/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: 'Dataset v1 Report' }));
    expect(screen.getByText(/"included_clean_cases": 1220/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: 'Exploratory ML Report' }));
    expect(screen.getByText(/"mae_mm": 9.6361/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: 'Provenance Manifest' }));
    expect(screen.getByText(/"skill_claimed": false/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Back to Farmer View/i }));
    await waitFor(() => {
      expect(screen.getByTestId('farmer-state-pill')).toBeInTheDocument();
    });
  });
});
