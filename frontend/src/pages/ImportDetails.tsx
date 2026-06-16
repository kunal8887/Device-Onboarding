import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getImport, getImportErrors, ImportTask, ImportError as ImportErrorType } from '../api/imports';
import { useSSE } from '../hooks/useSSE';
import StatusBadge from '../components/StatusBadge';
import ProgressBar from '../components/ProgressBar';
import ErrorTable from '../components/ErrorTable';
import MetricsCard from '../components/MetricsCard';
import { ArrowLeft, CheckCircle2, XCircle, FileText, Clock, Wifi } from 'lucide-react';

function ImportDetails() {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const [task, setTask] = useState<ImportTask | null>(null);
  const [errors, setErrors] = useState<ImportErrorType[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorsLoading, setErrorsLoading] = useState(false);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const isActiveTask = task?.status === 'PENDING' || task?.status === 'PROCESSING';

  const { progress } = useSSE({
    taskId: taskId || '',
    enabled: isActiveTask && !!taskId,
    onComplete: () => {
      if (taskId) {
        fetchTaskDetails(taskId);
        fetchErrors(taskId);
      }
    },
  });

  const fetchTaskDetails = async (id: string) => {
    try {
      const data = await getImport(id);
      setTask(data);
    } catch (err: any) {
      setFetchError(err.response?.data?.detail || 'Failed to load import details');
    }
  };

  const fetchErrors = async (id: string) => {
    try {
      setErrorsLoading(true);
      const data = await getImportErrors(id);
      setErrors(data);
    } catch {
      // Non-critical
    } finally {
      setErrorsLoading(false);
    }
  };

  useEffect(() => {
    if (!taskId) return;
    setLoading(true);
    Promise.all([fetchTaskDetails(taskId), fetchErrors(taskId)]).finally(() =>
      setLoading(false)
    );
  }, [taskId]);

  const displayData = progress
    ? {
        status: progress.status,
        processed_records: progress.processed_records,
        successful_records: progress.successful_records,
        failed_records: progress.failed_records,
        total_records: progress.total_records,
      }
    : task
    ? {
        status: task.status,
        processed_records: task.processed_records,
        successful_records: task.successful_records,
        failed_records: task.failed_records,
        total_records: task.total_records,
      }
    : null;

  const formatDate = (dateStr: string | null | undefined) => {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleString();
  };

  if (loading) {
    return (
      <div className="loading-container" style={{ minHeight: '400px' }}>
        <div className="spinner" />
        <span className="loading-text">Loading import details...</span>
      </div>
    );
  }

  if (fetchError) {
    return (
      <div className="empty-state" style={{ minHeight: '400px' }}>
        <p style={{ color: 'var(--color-error)', fontSize: '16px' }}>{fetchError}</p>
        <button className="btn btn-primary" onClick={() => navigate('/')} style={{ marginTop: '20px' }}>
          Back to Dashboard
        </button>
      </div>
    );
  }

  if (!task || !displayData) {
    return null;
  }

  return (
    <div>
      <div className="page-header" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <button
          className="btn btn-secondary btn-sm"
          onClick={() => navigate('/')}
          id="back-to-dashboard"
          aria-label="Back to dashboard"
        >
          <ArrowLeft size={16} />
        </button>
        <div style={{ flex: 1 }}>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            {task.file_name || 'Import Details'}
            <StatusBadge status={displayData.status} />
            {isActiveTask && (
              <Wifi size={18} color="var(--color-success)" style={{ animation: 'pulse-badge 2s ease-in-out infinite' }} />
            )}
          </h1>
          <p className="page-subtitle">Task ID: {task.task_id}</p>
        </div>
      </div>

      <div className="metrics-grid">
        <MetricsCard
          icon={<FileText size={22} />}
          value={displayData.total_records}
          label="Total Records"
          variant="accent"
        />
        <MetricsCard
          icon={<CheckCircle2 size={22} />}
          value={displayData.successful_records}
          label="Successful"
          variant="success"
        />
        <MetricsCard
          icon={<XCircle size={22} />}
          value={displayData.failed_records}
          label="Failed"
          variant="error"
        />
        <MetricsCard
          icon={<Clock size={22} />}
          value={displayData.processed_records}
          label="Processed"
          variant="warning"
        />
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-header">
          <h2 className="card-title">Processing Progress</h2>
        </div>
        <ProgressBar
          processed={displayData.processed_records}
          total={displayData.total_records}
          successful={displayData.successful_records}
          failed={displayData.failed_records}
          status={displayData.status}
        />
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-header">
          <h2 className="card-title">Import Details</h2>
        </div>
        <div className="details-grid">
          <div className="detail-item">
            <span className="detail-label">File Name</span>
            <span className="detail-value">{task.file_name || '—'}</span>
          </div>
          <div className="detail-item">
            <span className="detail-label">Status</span>
            <span className="detail-value"><StatusBadge status={displayData.status} /></span>
          </div>
          <div className="detail-item">
            <span className="detail-label">Created At</span>
            <span className="detail-value">{formatDate(task.created_at)}</span>
          </div>
          <div className="detail-item">
            <span className="detail-label">Started At</span>
            <span className="detail-value">{formatDate(task.started_at)}</span>
          </div>
          <div className="detail-item">
            <span className="detail-label">Completed At</span>
            <span className="detail-value">{formatDate(task.completed_at)}</span>
          </div>
          {task.error_summary && (
            <div className="detail-item" style={{ gridColumn: '1 / -1' }}>
              <span className="detail-label">Error Summary</span>
              <span className="detail-value" style={{ color: 'var(--color-error)' }}>
                {task.error_summary}
              </span>
            </div>
          )}
        </div>
      </div>

      {(errors.length > 0 || displayData.failed_records > 0) && (
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Validation Errors</h2>
            <span style={{ fontSize: '13px', color: 'var(--color-text-muted)' }}>
              {errors.length} errors loaded
            </span>
          </div>
          <ErrorTable errors={errors} loading={errorsLoading} />
        </div>
      )}
    </div>
  );
}

export default ImportDetails;
