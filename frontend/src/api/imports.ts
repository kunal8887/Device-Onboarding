import apiClient from './client';

export interface ImportTask {
  id: number;
  task_id: string;
  file_name: string | null;
  total_records: number;
  processed_records: number;
  successful_records: number;
  failed_records: number;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  error_summary: string | null;
  created_at: string;
  updated_at?: string;
}

export interface ImportError {
  id: number;
  import_task_id: number;
  row_number: number;
  device_id: string | null;
  error_message: string;
  created_at: string;
}

export interface UploadResponse {
  task_id: string;
  message: string;
}

export interface SSEProgress {
  status: string;
  processed_records: number;
  successful_records: number;
  failed_records: number;
  total_records: number;
  error?: string;
}

export async function uploadCSV(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await apiClient.post<UploadResponse>('/imports', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  });
  return response.data;
}

export async function listImports(skip = 0, limit = 50): Promise<ImportTask[]> {
  const response = await apiClient.get<ImportTask[]>('/imports', {
    params: { skip, limit },
  });
  return response.data;
}

export async function getImport(taskId: string): Promise<ImportTask> {
  const response = await apiClient.get<ImportTask>(`/imports/${taskId}`);
  return response.data;
}

export async function getImportErrors(
  taskId: string,
  skip = 0,
  limit = 100
): Promise<ImportError[]> {
  const response = await apiClient.get<ImportError[]>(`/imports/${taskId}/errors`, {
    params: { skip, limit },
  });
  return response.data;
}
