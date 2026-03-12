// Lightweight browser polyfill for Node's `process` global.
// Some third-party libraries (like @elevenlabs/elevenlabs-js) expect `process`
// to exist even in the browser. Vite does not provide this by default.

if (typeof window !== 'undefined') {
  // Preserve any existing process object, but ensure `env` exists.
  const existing = window.process || {};
  if (!existing.env) {
    existing.env = {};
  }
  window.process = existing;
}
