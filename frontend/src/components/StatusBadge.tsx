interface StatusBadgeProps {
  status: string;
}

function StatusBadge({ status }: StatusBadgeProps) {
  const statusLower = status.toLowerCase();

  let className = 'badge ';
  switch (statusLower) {
    case 'pending':
      className += 'badge-pending';
      break;
    case 'processing':
      className += 'badge-processing';
      break;
    case 'completed':
      className += 'badge-completed';
      break;
    case 'failed':
      className += 'badge-failed';
      break;
    default:
      className += 'badge-pending';
  }

  const dot = statusLower === 'processing' ? '●' : '';

  return (
    <span className={className} role="status" aria-label={`Status: ${status}`}>
      {dot && <span style={{ fontSize: '8px' }}>{dot}</span>}
      {status}
    </span>
  );
}

export default StatusBadge;
