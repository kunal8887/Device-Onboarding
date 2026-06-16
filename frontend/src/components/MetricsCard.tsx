import { ReactNode } from 'react';

interface MetricsCardProps {
  icon: ReactNode;
  value: string | number;
  label: string;
  variant?: 'accent' | 'success' | 'warning' | 'error';
}

function MetricsCard({ icon, value, label, variant = 'accent' }: MetricsCardProps) {
  return (
    <div className={`metric-card ${variant}`}>
      <div className={`metric-icon ${variant}`}>
        {icon}
      </div>
      <div className="metric-value">{typeof value === 'number' ? value.toLocaleString() : value}</div>
      <div className="metric-label">{label}</div>
    </div>
  );
}

export default MetricsCard;
