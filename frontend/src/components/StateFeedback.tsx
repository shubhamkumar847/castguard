import { AlertCircle, RefreshCw } from 'lucide-react';

export function LoadingCard() {
  return (
    <section className="card" aria-label="Loading forecast reliability check" aria-busy="true">
      <p>Checking forecast reliability…</p>
    </section>
  );
}

interface BackendErrorAlertProps {
  message: string;
  onRetry: () => void;
}

export function BackendErrorAlert({ message, onRetry }: BackendErrorAlertProps) {
  return (
    <div className="alert alert--error" role="alert">
      <div style={{ display: 'flex', gap: '10px', alignItems: 'flex-start' }}>
        <AlertCircle size={22} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Could not reach the forecast reliability service.</strong>
          <p style={{ marginTop: '6px', fontSize: '0.94rem' }}>
            {message} Check that the backend is running on port <code>8000</code>, or rely on
            official IMD warnings.
          </p>
        </div>
      </div>
      <button type="button" className="btn" onClick={onRetry}>
        <RefreshCw size={16} aria-hidden="true" />
        Try Again
      </button>
    </div>
  );
}

export function EmptyCasesAlert({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="alert alert--empty" role="status">
      <p>No replay cases are available from the backend service right now.</p>
      <button type="button" className="btn" onClick={onRetry}>
        <RefreshCw size={16} aria-hidden="true" />
        Check Again
      </button>
    </div>
  );
}
