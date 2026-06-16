import { useNavigate } from 'react-router-dom';
import { ImportTask } from '../api/imports';
import StatusBadge from './StatusBadge';
import { FileText, ExternalLink } from 'lucide-react';

interface ImportTableProps {
  imports: ImportTask[];
}

function ImportTable({ imports }: ImportTableProps) {
  const navigate = useNavigate();

  if (imports.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">
          <FileText size={64} />
        </div>
        <h3 className="empty-state-title">No imports yet</h3>
        <p className="empty-state-text">
          Upload a CSV file to start onboarding devices.
        </p>
        <button
          className="btn btn-primary"
          onClick={() => navigate('/upload')}
          id="upload-first-csv"
        >
          Upload CSV
        </button>
      </div>
    );
  }

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleString();
  };

  return (
    <div className="data-table-wrapper">
      <table className="data-table" id="imports-table">
        <thead>
          <tr>
            <th>File Name</th>
            <th>Status</th>
            <th>Total</th>
            <th>Successful</th>
            <th>Failed</th>
            <th>Created</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {imports.map((task) => (
            <tr key={task.task_id}>
              <td>
                <span className="table-link" onClick={() => navigate(`/imports/${task.task_id}`)}>
                  {task.file_name || 'Unknown'}
                </span>
              </td>
              <td>
                <StatusBadge status={task.status} />
              </td>
              <td>{task.total_records.toLocaleString()}</td>
              <td style={{ color: 'var(--color-success)' }}>
                {task.successful_records.toLocaleString()}
              </td>
              <td style={{ color: task.failed_records > 0 ? 'var(--color-error)' : 'inherit' }}>
                {task.failed_records.toLocaleString()}
              </td>
              <td style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>
                {formatDate(task.created_at)}
              </td>
              <td>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => navigate(`/imports/${task.task_id}`)}
                  id={`view-import-${task.task_id}`}
                  aria-label={`View details for ${task.file_name}`}
                >
                  <ExternalLink size={14} />
                  View
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default ImportTable;
