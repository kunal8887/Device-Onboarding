import { ImportError } from '../api/imports';
import { AlertCircle } from 'lucide-react';

interface ErrorTableProps {
  errors: ImportError[];
  loading?: boolean;
}

function ErrorTable({ errors, loading = false }: ErrorTableProps) {
  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner" />
        <span className="loading-text">Loading errors...</span>
      </div>
    );
  }

  if (errors.length === 0) {
    return (
      <div className="empty-state" style={{ padding: '40px 20px' }}>
        <div className="empty-state-icon">
          <AlertCircle size={48} />
        </div>
        <h3 className="empty-state-title">No validation errors</h3>
        <p className="empty-state-text">
          All records in this import were valid.
        </p>
      </div>
    );
  }

  return (
    <div className="data-table-wrapper">
      <table className="data-table" id="errors-table">
        <thead>
          <tr>
            <th>Row</th>
            <th>Device ID</th>
            <th>Error</th>
          </tr>
        </thead>
        <tbody>
          {errors.map((error) => (
            <tr key={error.id}>
              <td style={{ fontWeight: 600, color: 'var(--color-text-secondary)' }}>
                #{error.row_number}
              </td>
              <td>
                <code style={{
                  fontSize: '13px',
                  background: 'var(--color-bg-input)',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  color: 'var(--color-text-primary)',
                }}>
                  {error.device_id || '—'}
                </code>
              </td>
              <td style={{ color: 'var(--color-error)' }}>
                {error.error_message}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default ErrorTable;
