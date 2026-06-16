interface ProgressBarProps {
  processed: number;
  total: number;
  successful: number;
  failed: number;
  status: string;
}

function ProgressBar({ processed, total, successful, failed, status }: ProgressBarProps) {
  const percentage = total > 0 ? Math.round((processed / total) * 100) : 0;
  const statusLower = status.toLowerCase();

  let fillClass = 'progress-bar-fill';
  if (statusLower === 'completed') fillClass += ' completed';
  if (statusLower === 'failed') fillClass += ' failed';

  return (
    <div className="progress-container" role="progressbar" aria-valuenow={percentage} aria-valuemin={0} aria-valuemax={100}>
      <div className="progress-bar-wrapper">
        <div
          className={fillClass}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <div className="progress-text">
        <span>
          {processed.toLocaleString()} / {total.toLocaleString()} records
          {successful > 0 && (
            <span style={{ color: 'var(--color-success)', marginLeft: '12px' }}>
              ✓ {successful.toLocaleString()}
            </span>
          )}
          {failed > 0 && (
            <span style={{ color: 'var(--color-error)', marginLeft: '12px' }}>
              ✕ {failed.toLocaleString()}
            </span>
          )}
        </span>
        <span className="progress-percentage">{percentage}%</span>
      </div>
    </div>
  );
}

export default ProgressBar;
