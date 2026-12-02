import { AlertCircle, Clock, FilterX, RefreshCw } from 'lucide-react';

export function LoadingDashboardSkeleton() {
  return (
    <section aria-label="Loading forecast reliability data" aria-busy="true">
      <div className="dashboard-grid">
        <div className="skeleton" />
        <div className="skeleton" />
      </div>
    </section>
  );
}

interface ErrorAlertProps {
  message: string;
  onRetry: () => void;
  onSwitchToPreview: () => void;
}

export function BackendErrorAlert({
  message,
  onRetry,
  onSwitchToPreview,
}: ErrorAlertProps) {
  return (
    <div className="alert alert--error" role="alert">
      <div style={{ display: 'flex', gap: '10px', alignItems: 'flex-start' }}>
        <AlertCircle size={18} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Backend Replay API Unavailable</strong>
          <p style={{ margin: '4px 0 0', fontSize: '0.86rem' }}>
            {message} Start the backend with{' '}
            <code>PYTHONPATH=backend python -m castguard</code> or switch to Mocked UI State Previews.
          </p>
        </div>
      </div>
      <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }}>
        <button type="button" className="btn" onClick={onRetry}>
          <RefreshCw size={14} aria-hidden="true" /> Retry API
        </button>
        <button type="button" className="btn btn--primary" onClick={onSwitchToPreview}>
          Use Mocked Preview
        </button>
      </div>
    </div>
  );
}

export function StaleDataBanner({ issueTime }: { issueTime: string }) {
  return (
    <div className="alert alert--stale" role="status">
      <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
        <Clock size={18} aria-hidden="true" />
        <span>
          <strong>Stale Forecast Cycle Warning:</strong> Issue time <code>{issueTime}</code> lags
          expected operational cadence. Verify upstream data freshness before review.
        </span>
      </div>
    </div>
  );
}

export function EmptyFilterState({ onReset }: { onReset: () => void }) {
  return (
    <div className="alert alert--empty" role="status">
      <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
        <FilterX size={18} aria-hidden="true" />
        <span>No forecast reliability assessments match the selected filter combination.</span>
      </div>
      <button type="button" className="btn" onClick={onReset}>
        Reset Filters
      </button>
    </div>
  );
}
