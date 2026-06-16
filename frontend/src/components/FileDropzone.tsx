import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileSpreadsheet } from 'lucide-react';

interface FileDropzoneProps {
  onFileAccepted: (file: File) => void;
  disabled?: boolean;
}

function FileDropzone({ onFileAccepted, disabled = false }: FileDropzoneProps) {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        onFileAccepted(acceptedFiles[0]);
      }
    },
    [onFileAccepted]
  );

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.ms-excel': ['.csv'],
    },
    maxFiles: 1,
    disabled,
    multiple: false,
  });

  return (
    <div>
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? 'active' : ''} ${disabled ? 'disabled' : ''}`}
        id="csv-dropzone"
        role="button"
        aria-label="Upload CSV file"
      >
        <input {...getInputProps()} id="csv-file-input" />
        <div className="dropzone-icon">
          {isDragActive ? (
            <FileSpreadsheet size={28} />
          ) : (
            <Upload size={28} />
          )}
        </div>
        <p className="dropzone-text">
          {isDragActive ? (
            'Drop your CSV file here'
          ) : (
            <>
              Drag & drop your CSV file here, or{' '}
              <span className="dropzone-highlight">browse</span>
            </>
          )}
        </p>
        <p className="dropzone-subtext">
          Supports CSV files with device records. Maximum 10,000+ rows supported.
        </p>
      </div>
      {fileRejections.length > 0 && (
        <p style={{ color: 'var(--color-error)', marginTop: '12px', fontSize: '14px' }}>
          Invalid file type. Please upload a .csv file.
        </p>
      )}
    </div>
  );
}

export default FileDropzone;
