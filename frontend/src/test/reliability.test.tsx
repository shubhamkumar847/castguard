import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { resolveApiBase } from '../api/client';
import { VERIFIED_SMOKE_OPTION_ID } from '../components/ScreenDashboard';
import { TRANSLATIONS } from '../i18n/translations';
import type { HealthResponse, ReliabilityResponse } from '../types/reliability';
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

const SYNTHETIC_HEALTH: HealthResponse = {
  status: 'ok',
  mode: 'synthetic_replay_only',
  model_training: 'NOT_AUTHORIZED',
  live_ingestion: 'NOT_AUTHORIZED',
};

describe('CASTGUARD Full Specification (§1–§6) Verification', () => {
  it('enforces §3 ABSTAIN override in synthetic mode even when backend raw state is CAUTION', async () => {
    const sample = makeResponse({ state: 'CAUTION', p_bust: null, abstained: false });

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/health')) {
        return new Response(JSON.stringify(SYNTHETIC_HEALTH), { status: 200 });
      }
      if (url.endsWith('/api/v1/cases')) {
        return new Response(JSON.stringify({ cases: ['demo-001'] }), { status: 200 });
      }
      return new Response(JSON.stringify(sample), { status: 200 });
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toHaveTextContent('ABSTAIN — Not assessed');
    });

    // Mandatory §4 checklist items always visible
    expect(screen.getByTestId('permanent-mode-badge')).toHaveTextContent(
      'SYNTHETIC DEMO · RESEARCH PROTOTYPE',
    );
    expect(screen.getByTestId('mandatory-disclaimer-strip')).toHaveTextContent(
      /Complements, never replaces, IMD\/CWC official warnings\. Not a flood prediction/i,
    );
    expect(screen.getByTestId('abstention-reason-box')).toHaveTextContent(
      /Synthetic demonstration mode/i,
    );
    expect(screen.getAllByText(/point: 26\.5°N, 88\.75°E/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/Single 0\.25° grid cell only — NOT a Teesta basin average/i).length).toBeGreaterThanOrEqual(1);

    // §4 Dual UTC & IST timestamps
    expect(screen.getAllByText(/10 Jan 2026, 00:00 UTC/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/10 Jan 2026, 05:30 IST/i).length).toBeGreaterThanOrEqual(1);

    // §6 Claim firewall: never display percentages or numeric P(BUST) in synthetic mode
    expect(screen.getByTestId('p-bust-display')).toHaveTextContent('— (ABSTAIN)');
    expect(screen.queryByText(/0%/)).not.toBeInTheDocument();
    expect(screen.queryByText(/65%/)).not.toBeInTheDocument();
    expect(screen.queryByText(/flood probability/i)).not.toBeInTheDocument();

    // §5 Accessibility: role="status" and screen-reader badge label
    const badge = screen.getByTestId('reliability-badge');
    expect(badge).toHaveAttribute('role', 'status');
    expect(badge).toHaveTextContent('Abstain: reliability not assessed');
  });

  it('implements §3 Decision Table cleanly for validated TRUST/CAUTION vs unvalidated/null P(BUST)', () => {
    const validatedHealth: HealthResponse = {
      status: 'ok',
      mode: 'validated_production',
      model_training: 'APPROVED',
      live_ingestion: 'APPROVED',
    };
    const realTrust = makeResponse({
      state: 'TRUST',
      p_bust: 0.08,
      evidence: [{ fixture_type: 'LIVE_GEFS_V12' }],
      provenance: [{ source: 'gefs_v12', model: 'calibrated_lgbm_v1', model_status: 'VALIDATED' }],
    });
    const realCaution = makeResponse({
      state: 'CAUTION',
      p_bust: 0.62,
      evidence: [{ fixture_type: 'LIVE_GEFS_V12' }],
      provenance: [{ source: 'gefs_v12', model: 'calibrated_lgbm_v1', model_status: 'VALIDATED' }],
    });

    expect(resolveReliabilityDecision(realTrust, validatedHealth).effectiveState).toBe('TRUST');
    expect(resolveReliabilityDecision(realCaution, validatedHealth).effectiveState).toBe('CAUTION');

    // Any null p_bust or synthetic fixture MUST resolve to ABSTAIN
    expect(
      resolveReliabilityDecision({ ...realCaution, p_bust: null }, validatedHealth).effectiveState,
    ).toBe('ABSTAIN');
    expect(resolveReliabilityDecision(realCaution, SYNTHETIC_HEALTH).effectiveState).toBe('ABSTAIN');
  });

  it('navigates all 5 screens, toggles bilingual Bengali/Hindi/Nepali + a11y modes + verified smoke anchor', async () => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const sample = makeResponse({ state: 'CAUTION', p_bust: null });

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/health')) {
        return new Response(JSON.stringify(SYNTHETIC_HEALTH), { status: 200 });
      }
      if (url.endsWith('/api/v1/cases')) {
        return new Response(JSON.stringify({ cases: ['demo-001'] }), { status: 200 });
      }
      return new Response(JSON.stringify(sample), { status: 200 });
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toBeInTheDocument();
    });

    // Verify Hydrologist View toggle is intentionally removed for a simple default Dashboard
    expect(screen.queryByRole('button', { name: /Hydrologist View/i })).not.toBeInTheDocument();

    // Switch to verified 2019-07-10 retrospective smoke record and check UTC+IST + observed mm
    fireEvent.change(screen.getByLabelText(/Choose a sample or verified check/i), {
      target: { value: VERIFIED_SMOKE_OPTION_ID },
    });
    expect(screen.getByText('42.39 mm')).toBeInTheDocument();
    expect(screen.getAllByText(/43\.46 mm/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/-1\.07 mm/i)).toBeInTheDocument();
    expect(screen.getAllByText(/08:30 IST/i).length).toBeGreaterThanOrEqual(1);

    // Large Text + High Contrast toggles apply classes on <html> root for effective global scaling
    fireEvent.click(screen.getByRole('button', { name: /Aa\+ Large Text/i }));
    fireEvent.click(screen.getByRole('button', { name: /High Contrast/i }));
    expect(document.documentElement.classList.contains('theme-large-text')).toBe(true);
    expect(document.documentElement.classList.contains('theme-high-contrast')).toBe(true);

    // Switch to Bengali (primary regional language) and verify draft banner + badge wording
    fireEvent.change(screen.getByLabelText(/Language/i), { target: { value: 'bn' } });
    expect(screen.getByTestId('draft-translation-notice')).toBeInTheDocument();
    expect(screen.getByTestId('reliability-badge')).toHaveTextContent(
      TRANSLATIONS.bn.badges.ABSTAIN.badgeLabel,
    );

    fireEvent.change(screen.getByLabelText(/Language/i), { target: { value: 'en' } });
    expect(screen.queryByTestId('draft-translation-notice')).not.toBeInTheDocument();

    // Navigate Screen 2: Case History
    fireEvent.click(screen.getByRole('button', { name: 'Case History' }));
    expect(screen.getByTestId('case-history-table')).toHaveTextContent('REAL VERIFIED DATA');
    expect(screen.getByTestId('case-history-table')).toHaveTextContent('SYNTHETIC REPLAY');

    // Navigate Screen 3: Provenance
    fireEvent.click(screen.getByRole('button', { name: 'Provenance' }));
    expect(screen.getByText(/Screen 3 — Provenance/i)).toBeInTheDocument();
    expect(screen.getByText(/c551c563b3514d492a2de94c706c1c254d5826656738b4a8e7dbd83841344a5b/)).toBeInTheDocument();

    // Navigate Screen 4: Methodology & Scope
    fireEvent.click(screen.getByRole('button', { name: 'Methodology & Scope' }));
    expect(screen.getByText(/What CASTGUARD Does NOT Do/i)).toBeInTheDocument();
    expect(screen.getByText(/Aviation pilots/i)).toBeInTheDocument();

    // Navigate Screen 5 via footer "Scientific Version"
    fireEvent.click(screen.getByRole('button', { name: 'Scientific Version' }));
    expect(screen.getByText(/SCREEN 5 · DATASET & RESEARCH STATUS/i)).toBeInTheDocument();
    expect(screen.getByText('9.6361')).toBeInTheDocument();
  });

  it('never formats null/missing rainfall as 0 mm and formats dual UTC+IST accurately', () => {
    expect(formatMissingMm(null, '— (not available)')).toBe('— (not available)');
    expect(formatMissingMm(undefined, '—')).toBe('—');
    expect(formatMissingMm(0)).toBe('0.00 mm');

    const imdEnd = formatDualTimestamp('2019-07-11T03:00:00Z');
    expect(imdEnd.utc).toContain('03:00 UTC');
    expect(imdEnd.ist).toContain('08:30 IST');
  });

  it('reports friendly port-8000 error on HTTP 500 and validates ?api= safely', async () => {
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

    window.history.replaceState({}, '', '/?api=http://user:pass@127.0.0.1:8000');
    expect(resolveApiBase()).toBe('');
  });

  it('activates non-technical Kishan Mode with plain IST guidance across languages and exits cleanly', async () => {
    const sample = makeResponse({ state: 'CAUTION', p_bust: null });

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/health')) {
        return new Response(JSON.stringify(SYNTHETIC_HEALTH), { status: 200 });
      }
      if (url.endsWith('/api/v1/cases')) {
        return new Response(JSON.stringify({ cases: ['demo-001'] }), { status: 200 });
      }
      return new Response(JSON.stringify(sample), { status: 200 });
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId('reliability-badge')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByTestId('kishan-mode-toggle'));

    expect(screen.getByTestId('kishan-mode-shell')).toBeInTheDocument();
    expect(screen.getByTestId('permanent-mode-badge')).toHaveTextContent('SIMPLE FARMER VIEW');
    expect(screen.getByTestId('kishan-reliability-badge')).toHaveTextContent(
      'Cannot check reliably yet (Demo)',
    );
    expect(screen.getByTestId('kishan-advice-box')).toHaveTextContent(
      /Check your local IMD \/ Block agriculture or Panchayat/i,
    );
    // Technical nav tabs are hidden in Kishan Mode so non-technical users aren't overwhelmed
    expect(screen.queryByRole('button', { name: 'Provenance' })).not.toBeInTheDocument();

    // Check past rainfall example inside Kishan Mode
    fireEvent.change(screen.getByLabelText(/Choose a check/i), {
      target: { value: VERIFIED_SMOKE_OPTION_ID },
    });
    expect(screen.getByText(/42\.4 mm/i)).toBeInTheDocument();
    expect(screen.getByText(/43\.5 mm/i)).toBeInTheDocument();

    // Switch to Bengali in Kishan Mode
    fireEvent.change(screen.getByLabelText(/Language/i), { target: { value: 'bn' } });
    expect(screen.getByTestId('kishan-reliability-badge')).toHaveTextContent(
      TRANSLATIONS.bn.kishan.badges.ABSTAIN.label,
    );

    // Exit Kishan Mode and confirm workstation navigation tabs return
    fireEvent.click(screen.getByTestId('kishan-mode-toggle'));
    expect(screen.queryByTestId('kishan-mode-shell')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Provenance/i })).toBeInTheDocument();
  });
});
