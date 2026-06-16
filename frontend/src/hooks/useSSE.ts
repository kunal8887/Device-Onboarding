import { useEffect, useRef, useState, useCallback } from 'react';
import { SSEProgress } from '../api/imports';

interface UseSSEOptions {
  taskId: string;
  enabled?: boolean;
  onComplete?: (data: SSEProgress) => void;
}

interface UseSSEReturn {
  progress: SSEProgress | null;
  isConnected: boolean;
  error: string | null;
}

export function useSSE({ taskId, enabled = true, onComplete }: UseSSEOptions): UseSSEReturn {
  const [progress, setProgress] = useState<SSEProgress | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const onCompleteRef = useRef(onComplete);

  onCompleteRef.current = onComplete;

  const cleanup = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setIsConnected(false);
    }
  }, []);

  useEffect(() => {
    if (!enabled || !taskId) {
      return;
    }

    cleanup();

    const url = `/api/imports/${taskId}/events`;
    const es = new EventSource(url);
    eventSourceRef.current = es;

    es.onopen = () => {
      setIsConnected(true);
      setError(null);
    };

    es.onmessage = (event) => {
      try {
        const data: SSEProgress = JSON.parse(event.data);
        setProgress(data);

        if (data.status === 'COMPLETED' || data.status === 'FAILED') {
          onCompleteRef.current?.(data);
          setTimeout(() => cleanup(), 500);
        }
      } catch (e) {
        console.error('Failed to parse SSE data:', e);
      }
    };

    es.onerror = () => {
      setError('Connection lost. Retrying...');
      setIsConnected(false);
    };

    return cleanup;
  }, [taskId, enabled, cleanup]);

  return { progress, isConnected, error };
}
