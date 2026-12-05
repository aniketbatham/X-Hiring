import type { HealthResponse, MatchRequestPayload, MatchResponse } from "./types";

async function parseError(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as { detail?: unknown };
    if (typeof data.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail.map((item) => item?.msg ?? JSON.stringify(item)).join("; ");
    }
  } catch {
    // Fallback to HTTP status message
  }
  return `Request failed with status ${res.status}`;
}

export async function apiRequest<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/api/health");
}

export function analyzeMatch(payload: MatchRequestPayload): Promise<MatchResponse> {
  return apiRequest<MatchResponse>("/api/match", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
