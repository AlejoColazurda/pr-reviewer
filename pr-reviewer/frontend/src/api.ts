export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function handleResponse(response: Response) {
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw { detail: errorData.detail || `HTTP ${response.status}`, status: response.status };
  }
  return response.json();
}

export async function analyze(payload: { repo_url: string; base_ref: string; head_ref: string; token?: string; }) {
  const r = await fetch(`${API_URL}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return handleResponse(r);
}

export async function summarize(findings: any[]) {
  const r = await fetch(`${API_URL}/summarize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ findings })
  });
  return handleResponse(r);
}
