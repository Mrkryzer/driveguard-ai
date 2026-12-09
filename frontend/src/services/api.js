/**
 * DriveGuard AI API & WebSocket client.
 * Supports same-origin FastAPI serving, Vite dev proxy, or custom backend URL from Settings.
 */

const STORAGE_KEY_BACKEND = "driveguard_backend_url";

export function getBackendBaseUrl() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY_BACKEND);
    if (saved && saved.trim()) {
      return saved.trim().replace(/\/+$/, "");
    }
  } catch {
    // ignore storage failures
  }
  return "";
}

export function setBackendBaseUrl(url) {
  try {
    if (!url || !url.trim()) {
      localStorage.removeItem(STORAGE_KEY_BACKEND);
    } else {
      localStorage.setItem(STORAGE_KEY_BACKEND, url.trim().replace(/\/+$/, ""));
    }
  } catch {
    // ignore
  }
}

export function buildApiUrl(path) {
  const base = getBackendBaseUrl();
  return `${base}${path}`;
}

export function buildWsUrl(path) {
  const base = getBackendBaseUrl();
  if (base) {
    const wsBase = base.replace(/^http:/i, "ws:").replace(/^https:/i, "wss:");
    return `${wsBase}${path}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}${path}`;
}

async function request(path, options = {}) {
  const res = await fetch(buildApiUrl(path), {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  getHealth: () => request("/api/health"),
  getModels: () => request("/api/models"),
  getSessions: (limit = 30) => request(`/api/sessions?limit=${limit}`),
  createSession: (payload) =>
    request("/api/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getSession: (sessionId) => request(`/api/sessions/${sessionId}`),
  stopSession: (sessionId, durationSeconds) =>
    request(`/api/sessions/${sessionId}/stop`, {
      method: "POST",
      body: JSON.stringify({ duration_seconds: durationSeconds }),
    }),
  getSessionReport: (sessionId) => request(`/api/sessions/${sessionId}/report`),
  getAnalyticsSummary: () => request("/api/analytics/summary"),
  getAlerts: (limit = 50) => request(`/api/alerts?limit=${limit}`),
  ackAlert: (alertId) => request(`/api/alerts/${alertId}/ack`, { method: "POST" }),
  getSettings: () => request("/api/settings"),
  updateSettings: (payload) =>
    request("/api/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
