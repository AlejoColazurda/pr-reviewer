export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function checkHealth() {
  const r = await fetch(`${API_URL}/health`);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

export async function analyze(payload: { repo_url: string; base_ref: string; head_ref: string; token?: string; }) {
  const r = await fetch(`${API_URL}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  
  if (!r.ok) {
    const error = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
    throw new Error(error.detail || error.error || `HTTP ${r.status}`);
  }
  
  return r.json();
}

export async function summarize(findings: any[]) {
  const r = await fetch(`${API_URL}/summarize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ findings })
  });
  
  if (!r.ok) {
    const error = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
    throw new Error(error.detail || error.error || `HTTP ${r.status}`);
  }
  
  return r.json();
}
