import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { uploadCSV } from '../api/imports';
import { useToast } from '../components/Toast';
import FileDropzone from '../components/FileDropzone';
import { FileSpreadsheet, Upload as UploadIcon, X, Loader2 } from 'lucide-react';

function Upload() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const navigate = useNavigate();
  const { addToast } = useToast();

  const handleFileAccepted = (file: File) => {
    setSelectedFile(file);
    addToast(`Selected: ${file.name}`, 'info');
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setUploading(true);
    try {
      const result = await uploadCSV(selectedFile);
      addToast('File uploaded successfully! Processing started.', 'success');
      navigate(`/imports/${result.task_id}`);
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Upload failed. Please try again.';
      addToast(message, 'error');
    } finally {
      setUploading(false);
    }
  };

  const handleClear = () => {
    setSelectedFile(null);
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Upload CSV</h1>
        <p className="page-subtitle">
          Upload a CSV file containing device records for bulk onboarding
        </p>
      </div>

      <div className="card upload-card">
        <FileDropzone onFileAccepted={handleFileAccepted} disabled={uploading} />

        {selectedFile && (
          <div className="file-info">
            <div className="file-info-icon">
              <FileSpreadsheet size={22} />
            </div>
            <div className="file-info-details">
              <div className="file-info-name">{selectedFile.name}</div>
              <div className="file-info-size">{formatFileSize(selectedFile.size)}</div>
            </div>
            <div className="file-info-actions">
              <button
                className="btn btn-secondary btn-sm"
                onClick={handleClear}
                disabled={uploading}
                id="clear-file"
                aria-label="Remove selected file"
              >
                <X size={14} />
                Remove
              </button>
              <button
                className="btn btn-primary btn-sm"
                onClick={handleUpload}
                disabled={uploading}
                id="upload-csv-btn"
              >
                {uploading ? (
                  <>
                    <Loader2 size={14} style={{ animation: 'spin 0.8s linear infinite' }} />
                    Uploading...
                  </>
                ) : (
                  <>
                    <UploadIcon size={14} />
                    Upload & Process
                  </>
                )}
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="card upload-card" style={{ marginTop: '20px' }}>
        <h3 className="card-title" style={{ marginBottom: '16px' }}>CSV Format Requirements</h3>
        <div style={{ fontSize: '14px', color: 'var(--color-text-secondary)', lineHeight: 1.8 }}>
          <p style={{ marginBottom: '12px' }}>Your CSV file must include the following columns:</p>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px 24px' }}>
            <div>
              <code style={{ color: 'var(--color-accent)', fontSize: '13px' }}>device_id</code>
              <span style={{ color: 'var(--color-error)', fontSize: '11px', marginLeft: '4px' }}>required</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-accent)', fontSize: '13px' }}>serial_number</code>
              <span style={{ color: 'var(--color-error)', fontSize: '11px', marginLeft: '4px' }}>required</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-accent)', fontSize: '13px' }}>mac_address</code>
              <span style={{ color: 'var(--color-error)', fontSize: '11px', marginLeft: '4px' }}>required</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-accent)', fontSize: '13px' }}>device_type</code>
              <span style={{ color: 'var(--color-error)', fontSize: '11px', marginLeft: '4px' }}>required</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>manufacturer</code>
              <span style={{ color: 'var(--color-text-muted)', fontSize: '11px', marginLeft: '4px' }}>optional</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>firmware_version</code>
              <span style={{ color: 'var(--color-text-muted)', fontSize: '11px', marginLeft: '4px' }}>optional</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>ip_address</code>
              <span style={{ color: 'var(--color-text-muted)', fontSize: '11px', marginLeft: '4px' }}>optional</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>location</code>
              <span style={{ color: 'var(--color-text-muted)', fontSize: '11px', marginLeft: '4px' }}>optional</span>
            </div>
            <div>
              <code style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>purchase_date</code>
              <span style={{ color: 'var(--color-text-muted)', fontSize: '11px', marginLeft: '4px' }}>optional, YYYY-MM-DD</span>
            </div>
          </div>
          <p style={{ marginTop: '16px', fontSize: '13px', color: 'var(--color-text-muted)' }}>
            MAC address format: XX:XX:XX:XX:XX:XX · IPv4 only · Supports 10,000+ rows
          </p>
        </div>
      </div>
    </div>
  );
}

export default Upload;
