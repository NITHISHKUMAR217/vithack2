const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<any>("/api/health"),
  catalog: () => request<any>("/api/catalog"),

  getVillage: () => request<{ profile: any; builders: any[]; wars: any[] }>("/api/village"),
  updateVillage: (body: any) =>
    request<any>("/api/village", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  resetDemo: () => request<any>("/api/village/reset-demo", { method: "POST" }),

  upsertBuilder: (body: any) =>
    request<any>("/api/builders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteBuilder: (id: number) => request<any>(`/api/builders/${id}`, { method: "DELETE" }),

  createWar: (body: any) =>
    request<any>("/api/wars", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteWar: (id: number) => request<any>(`/api/wars/${id}`, { method: "DELETE" }),

  analyzeFrame: (body: any) =>
    request<any>("/api/war-room/analyze-frame", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  analyzeUpload: (formData: FormData) =>
    request<any>("/api/war-room/analyze-upload", {
      method: "POST",
      body: formData,
    }),
  listSessions: () => request<any[]>("/api/war-room/sessions"),

  sendLiveFrame: (body: any) =>
    request<any>("/api/live/frame", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  analyzeDefense: (formData: FormData) =>
    request<any>("/api/defense/analyze", {
      method: "POST",
      body: formData,
    }),

  getUpgradePlan: (allowHeroOverride = false) =>
    request<any>(`/api/upgrades/plan?allow_hero_override=${allowHeroOverride}`),

  listArmies: () => request<any[]>("/api/armies"),
  validateArmy: (body: any) =>
    request<any>("/api/armies/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  saveArmy: (body: any) =>
    request<any>("/api/armies", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  getWarReadiness: () => request<any>("/api/war-prep/readiness"),

  compareStrategies: (body: any) =>
    request<any>("/api/strategy/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  listBattles: () => request<any[]>("/api/battles"),
  analyzeReplay: (formData: FormData) =>
    request<any>("/api/battles/analyze-replay", {
      method: "POST",
      body: formData,
    }),
  analyzeDemoReplay: () => request<any>("/api/battles/analyze-demo-replay", { method: "POST" }),
  analyticsSummary: () => request<any>("/api/analytics/summary"),
};

export function getWarRoomWsUrl(): string {
  const configured = import.meta.env.VITE_WS_BASE_URL;
  if (configured) return `${configured}/ws/war-room`;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws/war-room`;
}
