import { useState, useEffect } from 'react';
import { useImports } from '../hooks/useImports';
import { listDevices } from '../api/devices';
import ImportTable from '../components/ImportTable';
import MetricsCard from '../components/MetricsCard';
import { FileStack, CheckCircle2, XCircle, Clock, RefreshCw } from 'lucide-react';

function Dashboard() {
  const { imports, loading, error, refresh } = useImports();
  
  // State for database devices count
  const [deviceStats, setDeviceStats] = useState({
    router: 0,
    switch: 0,
    access_point: 0,
    firewall: 0,
    total: 0
  });

  const fetchStats = async () => {
    try {
      const allDevices = await listDevices(0, 1000);
      const stats = {
        router: 0,
        switch: 0,
        access_point: 0,
        firewall: 0,
        total: allDevices.length
      };
      allDevices.forEach(d => {
        const type = d.device_type?.toLowerCase();
        if (type === 'router') stats.router++;
        else if (type === 'switch') stats.switch++;
        else if (type === 'access_point' || type === 'access-point' || type === 'access_point') stats.access_point++;
        else if (type === 'firewall') stats.firewall++;
      });
      setDeviceStats(stats);
    } catch (err) {
      console.error("Failed to fetch device stats", err);
    }
  };

  useEffect(() => {
    const interval = setInterval(() => {
      refresh();
    }, 15000);
    return () => clearInterval(interval);
  }, [refresh]);

  useEffect(() => {
    fetchStats();
  }, [imports]);

  const handleRefreshAll = () => {
    refresh();
    fetchStats();
  };

  const totalImports = imports.length;
  const completedImports = imports.filter((i) => i.status === 'COMPLETED').length;
  const failedImports = imports.filter((i) => i.status === 'FAILED').length;
  const processingImports = imports.filter((i) => i.status === 'PROCESSING').length;
  
  const totalSuccess = imports.reduce((sum, i) => sum + i.successful_records, 0);
  const totalFailed = imports.reduce((sum, i) => sum + i.failed_records, 0);
  const totalRecords = totalSuccess + totalFailed;
  
  // Onboarding Success Rate
  const successRate = totalRecords > 0 ? Math.round((totalSuccess / totalRecords) * 100) : 100;
  
  // Donut SVG constants
  const radius = 60;
  const strokeWidth = 10;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (successRate / 100) * circumference;

  // Horizontal bar data
  const maxDeviceCount = Math.max(deviceStats.router, deviceStats.switch, deviceStats.access_point, deviceStats.firewall, 1);
  const deviceTypesData = [
    { name: 'Routers', count: deviceStats.router, color: 'var(--color-accent)' },
    { name: 'Switches', count: deviceStats.switch, color: 'var(--color-accent-pink)' },
    { name: 'Access Points', count: deviceStats.access_point, color: 'var(--color-info)' },
    { name: 'Firewalls', count: deviceStats.firewall, color: 'var(--color-warning)' }
  ];

  return (
    <div>
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Overview of device onboarding operations</p>
        </div>
        <button className="btn btn-secondary" onClick={handleRefreshAll} id="refresh-dashboard" aria-label="Refresh data">
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="metrics-grid">
        <MetricsCard
          icon={<FileStack size={22} />}
          value={totalImports}
          label="Total Imports"
          variant="accent"
        />
        <MetricsCard
          icon={<CheckCircle2 size={22} />}
          value={totalSuccess}
          label="Devices Onboarded"
          variant="success"
        />
        <MetricsCard
          icon={<XCircle size={22} />}
          value={totalFailed}
          label="Failed Records"
          variant="error"
        />
        <MetricsCard
          icon={<Clock size={22} />}
          value={processingImports}
          label="In Progress"
          variant="warning"
        />
      </div>

      {/* Analytics Micro-charts Grid */}
      <div className="analytics-grid">
        <div className="card chart-card">
          <div className="card-header" style={{ marginBottom: '10px' }}>
            <h2 className="card-title">Onboarding Efficiency</h2>
          </div>
          <div className="donut-container">
            <svg width="150" height="150" viewBox="0 0 150 150" style={{ transform: 'rotate(-90deg)' }}>
              <circle
                cx="75"
                cy="75"
                r={radius}
                fill="transparent"
                stroke="var(--color-bg-input)"
                strokeWidth={strokeWidth}
              />
              <circle
                cx="75"
                cy="75"
                r={radius}
                fill="transparent"
                stroke="var(--color-accent)"
                strokeWidth={strokeWidth}
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                style={{ transition: 'stroke-dashoffset var(--transition-slow)' }}
              />
            </svg>
            <div className="donut-text">
              <span className="donut-value">{successRate}%</span>
              <span className="donut-label">Success Rate</span>
            </div>
          </div>
        </div>

        <div className="card chart-card">
          <div className="card-header" style={{ marginBottom: '10px' }}>
            <h2 className="card-title">Device Types Distribution</h2>
          </div>
          <div className="bar-chart-container">
            {deviceTypesData.map((type, idx) => {
              const widthPercentage = (type.count / maxDeviceCount) * 100;
              return (
                <div key={idx} className="bar-row">
                  <div className="bar-info">
                    <span className="bar-label">{type.name}</span>
                    <span className="bar-count">{type.count}</span>
                  </div>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{
                        width: `${widthPercentage}%`,
                        backgroundColor: type.color
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Recent Imports Table */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Recent Imports</h2>
          <span style={{ fontSize: '13px', color: 'var(--color-text-muted)' }}>
            {completedImports} completed · {failedImports} failed
          </span>
        </div>
        {loading ? (
          <div className="loading-container">
            <div className="spinner" />
            <span className="loading-text">Loading imports...</span>
          </div>
        ) : error ? (
          <div className="empty-state">
            <p style={{ color: 'var(--color-error)' }}>{error}</p>
            <button className="btn btn-primary" onClick={handleRefreshAll} style={{ marginTop: '16px' }}>
              Retry
            </button>
          </div>
        ) : (
          <ImportTable imports={imports} />
        )}
      </div>
    </div>
  );
}

export default Dashboard;
