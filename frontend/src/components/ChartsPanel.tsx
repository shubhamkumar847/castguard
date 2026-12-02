import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from 'chart.js';
import { Bar, Line } from 'react-chartjs-2';
import type { ReliabilityResponse } from '../types/reliability';
import { extractPrimaryFeatures, formatPBust } from '../utils/formatters';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
);

interface ChartsPanelProps {
  response: ReliabilityResponse;
}

export function ChartsPanel({ response }: ChartsPanelProps) {
  const features = extractPrimaryFeatures(response);
  const pBust = formatPBust(response);

  const spread = typeof features.ensemble_spread === 'number' ? features.ensemble_spread : 0;
  const disagreement =
    typeof features.model_disagreement === 'number' ? features.model_disagreement : 0;
  const ood = typeof features.ood_score === 'number' ? features.ood_score : 0;

  // Illustrative cycle context anchored at active t0; withheld on ABSTAIN.
  const cycleLabels = ['t0 - 24h', 't0 - 12h', 't0 (Active)', 't0 + 12h (Projected)'];
  const activeScore = pBust.withheld ? null : Number((response.p_bust ?? 0).toFixed(2));
  const trajectorySeries = pBust.withheld
    ? [0.22, 0.41, null, null]
    : [0.2, Math.max(0.15, Number(((activeScore ?? 0.2) - 0.14).toFixed(2))), activeScore, null];

  const trajectoryData = {
    labels: cycleLabels,
    datasets: [
      {
        label: 'P(BUST) — Forecast-Error Probability',
        data: trajectorySeries,
        borderColor: '#38bdf8',
        backgroundColor: 'rgba(56, 189, 248, 0.25)',
        tension: 0.25,
        spanGaps: false,
        pointRadius: 5,
      },
    ],
  };

  const trajectoryOptions = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: {
        min: 0,
        max: 1,
        ticks: { color: '#94a3b8' },
        grid: { color: 'rgba(148,163,184,0.12)' },
      },
      x: {
        ticks: { color: '#94a3b8' },
        grid: { color: 'rgba(148,163,184,0.08)' },
      },
    },
    plugins: {
      legend: { labels: { color: '#e2e8f0' } },
    },
  };

  const featureBarData = {
    labels: ['Ensemble Spread', 'Model Disagreement', 'OOD Score'],
    datasets: [
      {
        label: 'Observed at t0',
        data: [spread, disagreement, ood],
        backgroundColor: ['#38bdf8', '#f59e0b', '#a78bfa'],
        borderRadius: 6,
      },
      {
        label: 'Prototype Safety Trigger',
        data: [1.5, 2.0, 0.8],
        backgroundColor: 'rgba(148, 163, 184, 0.28)',
        borderRadius: 6,
      },
    ],
  };

  const barOptions = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: {
        beginAtZero: true,
        ticks: { color: '#94a3b8' },
        grid: { color: 'rgba(148,163,184,0.12)' },
      },
      x: {
        ticks: { color: '#94a3b8' },
        grid: { color: 'rgba(148,163,184,0.08)' },
      },
    },
    plugins: {
      legend: { labels: { color: '#e2e8f0' } },
    },
  };

  return (
    <section className="charts-grid" aria-label="Reliability trajectory and evidence charts">
      <article className="card">
        <div className="card__header">
          <div>
            <h2 className="card__title">Cycle Reliability Trajectory</h2>
            <p className="card__subtitle">
              Active t0 point paired with illustrative prior-cycle context (null = withheld/unissued)
            </p>
          </div>
          <span className="pill pill--mocked">ILLUSTRATIVE CONTEXT</span>
        </div>
        <div className="chart-box">
          <Line data={trajectoryData} options={trajectoryOptions} />
        </div>
      </article>

      <article className="card">
        <div className="card__header">
          <div>
            <h2 className="card__title">Source & Signal Comparison</h2>
            <p className="card__subtitle">
              Active diagnostic features against deterministic prototype thresholds
            </p>
          </div>
          <span className="pill pill--synthetic">SYNTHETIC THRESHOLDS</span>
        </div>
        <div className="chart-box">
          <Bar data={featureBarData} options={barOptions} />
        </div>
      </article>
    </section>
  );
}
