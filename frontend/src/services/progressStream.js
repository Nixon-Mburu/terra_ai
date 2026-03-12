// Service to connect to backend progress stream via EventSource (SSE)
export function subscribeToProgress(onMessage) {
  const source = new EventSource('/api/progress-stream');
  source.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage(data);
    } catch (e) {
      // Ignore malformed events
    }
  };
  return () => source.close();
}
