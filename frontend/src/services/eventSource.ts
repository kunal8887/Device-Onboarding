/**
 * Event source service for SSE connections.
 * Provides a factory function for creating configured EventSource instances.
 */

export function createEventSource(taskId: string): EventSource {
  const url = `/api/imports/${taskId}/events`;
  return new EventSource(url);
}
