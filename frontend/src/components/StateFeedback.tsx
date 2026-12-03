import { AlertCircle, RefreshCw } from 'lucide-react';
import type { LanguageStrings } from '../i18n/translations';

export function LoadingCard({ text = 'Checking forecast reliability…' }: { text?: string }) {
  return (
    <section className="card" aria-label="Loading forecast reliability check" aria-busy="true">
      <p>{text}</p>
    </section>
  );
}

interface BackendErrorAlertProps {
  message: string;
  onRetry: () => void;
  t?: LanguageStrings;
}

export function BackendErrorAlert({ message, onRetry, t }: BackendErrorAlertProps) {
  return (
    <div className="alert alert--error" role="alert">
      <div style={{ display: 'flex', gap: '10px', alignItems: 'flex-start' }}>
        <AlertCircle size={22} aria-hidden="true" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>{t?.errorTitle ?? 'Could not reach the forecast reliability service.'}</strong>
          <p style={{ marginTop: '6px', fontSize: '0.94rem' }}>
            {message}{' '}
            {t?.errorHint ??
              'Check that the backend is running on port 8000, or rely on official IMD warnings.'}
          </p>
        </div>
      </div>
      <button type="button" className="btn" onClick={onRetry}>
        <RefreshCw size={16} aria-hidden="true" />
        {t?.tryAgain ?? 'Try Again'}
      </button>
    </div>
  );
}

export function EmptyCasesAlert({
  onRetry,
  t,
}: {
  onRetry: () => void;
  t?: LanguageStrings;
}) {
  return (
    <div className="alert alert--empty" role="status">
      <p>{t?.emptyCases ?? 'No replay cases are available from the backend service right now.'}</p>
      <button type="button" className="btn" onClick={onRetry}>
        <RefreshCw size={16} aria-hidden="true" />
        {t?.checkAgain ?? 'Check Again'}
      </button>
    </div>
  );
}
