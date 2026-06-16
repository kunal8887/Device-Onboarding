import { useState, useEffect, useCallback } from 'react';
import { listDevices, Device } from '../api/devices';
import { Cpu, RefreshCw, HardDrive, Search, Download } from 'lucide-react';
import MetricsCard from '../components/MetricsCard';

function Devices() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const limit = 25;

  // Search and filter states
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [deviceType, setDeviceType] = useState('');
  const [manufacturer, setManufacturer] = useState('');

  const fetchDevices = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await listDevices(page * limit, limit, search, deviceType, manufacturer);
      setDevices(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load onboarded devices');
    } finally {
      setLoading(false);
    }
  }, [page, search, deviceType, manufacturer]);

  useEffect(() => {
    fetchDevices();
  }, [fetchDevices]);

  const handleSearch = () => {
    setSearch(searchInput);
    setPage(0);
  };

  const handleResetSearch = () => {
    setSearchInput('');
    setSearch('');
    setPage(0);
  };

  const handleExportCSV = async () => {
    try {
      // Fetch matching devices with high limit (up to 1000 records) to export the matching set
      const allMatched = await listDevices(0, 1000, search, deviceType, manufacturer);
      if (allMatched.length === 0) {
        alert("No device records match the current filters to export.");
        return;
      }
      
      const headers = ["Device ID", "Serial Number", "MAC Address", "Type", "Manufacturer", "IP Address", "Location", "Purchase Date", "Onboarded At"];
      const csvRows = [
        headers.join(","),
        ...allMatched.map(d => [
          `"${d.device_id || ''}"`,
          `"${d.serial_number || ''}"`,
          `"${d.mac_address || ''}"`,
          `"${d.device_type || ''}"`,
          `"${d.manufacturer || ''}"`,
          `"${d.ip_address || ''}"`,
          `"${d.location || ''}"`,
          `"${d.purchase_date || ''}"`,
          `"${d.created_at ? new Date(d.created_at).toISOString() : ''}"`
        ].join(","))
      ];
      
      const csvString = csvRows.join("\n");
      const blob = new Blob([csvString], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.setAttribute("href", url);
      link.setAttribute("download", `devices_export_${new Date().toISOString().split('T')[0]}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err) {
      console.error("Failed to export devices CSV", err);
    }
  };

  const formatDate = (dateStr: string | null | undefined) => {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleString();
  };

  return (
    <div>
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 className="page-title">Onboarded Devices</h1>
          <p className="page-subtitle">Inventory of all successfully registered devices in the network</p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button className="btn btn-secondary" onClick={fetchDevices} id="refresh-devices" aria-label="Refresh devices">
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>
      </div>

      <div className="metrics-grid">
        <MetricsCard
          icon={<Cpu size={22} />}
          value={devices.length + (page * limit)}
          label="Loaded Records"
          variant="success"
        />
        <MetricsCard
          icon={<HardDrive size={22} />}
          value={`Page ${page + 1}`}
          label="Navigation Page"
          variant="accent"
        />
      </div>

      {/* Filters Toolbar */}
      <div className="card" style={{ marginBottom: '24px', padding: '16px 20px' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', flex: 1, minWidth: '300px', gap: '8px' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)' }} />
              <input
                type="text"
                style={{
                  background: 'var(--color-bg-input)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-md)',
                  color: 'var(--color-text-primary)',
                  padding: '10px 12px 10px 36px',
                  fontSize: '14px',
                  width: '100%',
                  outline: 'none',
                  transition: 'border-color var(--transition-fast)'
                }}
                placeholder="Search ID, Serial, MAC, IP..."
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleSearch();
                }}
              />
            </div>
            <button className="btn btn-primary btn-sm" onClick={handleSearch} style={{ height: '40px' }}>
              Search
            </button>
            {(search || searchInput) && (
              <button className="btn btn-secondary btn-sm" onClick={handleResetSearch} style={{ height: '40px' }}>
                Clear
              </button>
            )}
          </div>
          
          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
            <select
              style={{
                background: 'var(--color-bg-input)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-md)',
                color: 'var(--color-text-primary)',
                padding: '10px 16px',
                fontSize: '14px',
                height: '40px',
                cursor: 'pointer',
                outline: 'none'
              }}
              value={deviceType}
              onChange={(e) => {
                setDeviceType(e.target.value);
                setPage(0);
              }}
            >
              <option value="">All Types</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="access_point">Access Point</option>
              <option value="firewall">Firewall</option>
            </select>

            <select
              style={{
                background: 'var(--color-bg-input)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-md)',
                color: 'var(--color-text-primary)',
                padding: '10px 16px',
                fontSize: '14px',
                height: '40px',
                cursor: 'pointer',
                outline: 'none'
              }}
              value={manufacturer}
              onChange={(e) => {
                setManufacturer(e.target.value);
                setPage(0);
              }}
            >
              <option value="">All Manufacturers</option>
              <option value="Cisco">Cisco</option>
              <option value="Juniper">Juniper</option>
              <option value="Aruba">Aruba</option>
              <option value="Palo Alto">Palo Alto</option>
              <option value="HPE">HPE</option>
            </select>

            <button className="btn btn-secondary" onClick={handleExportCSV} style={{ height: '40px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Download size={15} />
              Export CSV
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Device Records Table</h2>
        </div>

        {loading ? (
          <div className="loading-container">
            <div className="spinner" />
            <span className="loading-text">Loading devices...</span>
          </div>
        ) : error ? (
          <div className="empty-state">
            <p style={{ color: 'var(--color-error)' }}>{error}</p>
            <button className="btn btn-primary" onClick={fetchDevices} style={{ marginTop: '16px' }}>
              Retry
            </button>
          </div>
        ) : devices.length === 0 ? (
          <div className="empty-state">
            <Cpu size={48} style={{ color: 'var(--color-text-muted)', marginBottom: '16px' }} />
            <p style={{ color: 'var(--color-text-muted)', fontSize: '15px' }}>No onboarded devices match the current filters.</p>
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="error-table" style={{ width: '100%', borderCollapse: 'collapse', marginTop: '8px' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left', padding: '12px' }}>Device ID</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>Serial Number</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>MAC Address</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>Type</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>Manufacturer</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>IP Address</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>Location</th>
                  <th style={{ textAlign: 'left', padding: '12px' }}>Onboarded At</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                    <td style={{ padding: '12px', fontWeight: '600', color: 'var(--color-accent)' }}>{device.device_id}</td>
                    <td style={{ padding: '12px' }}>{device.serial_number}</td>
                    <td style={{ padding: '12px', fontFamily: 'monospace' }}>{device.mac_address}</td>
                    <td style={{ padding: '12px' }}>
                      <span className="badge badge-warning" style={{ textTransform: 'capitalize' }}>{device.device_type}</span>
                    </td>
                    <td style={{ padding: '12px' }}>{device.manufacturer || '—'}</td>
                    <td style={{ padding: '12px', fontFamily: 'monospace' }}>{device.ip_address || '—'}</td>
                    <td style={{ padding: '12px' }}>{device.location || '—'}</td>
                    <td style={{ padding: '12px', color: 'var(--color-text-muted)', fontSize: '13px' }}>{formatDate(device.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '16px', borderTop: '1px solid var(--color-border)', marginTop: '8px' }}>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0}
              >
                Previous
              </button>
              <span style={{ fontSize: '14px', alignSelf: 'center', color: 'var(--color-text-muted)' }}>
                Page {page + 1}
              </span>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => setPage((p) => p + 1)}
                disabled={devices.length < limit}
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Devices;
