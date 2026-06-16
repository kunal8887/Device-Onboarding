import { useState, useEffect, useCallback } from 'react';
import { ImportTask, listImports } from '../api/imports';

interface UseImportsReturn {
  imports: ImportTask[];
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

export function useImports(): UseImportsReturn {
  const [imports, setImports] = useState<ImportTask[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchImports = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await listImports();
      setImports(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load imports');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchImports();
  }, [fetchImports]);

  return { imports, loading, error, refresh: fetchImports };
}
