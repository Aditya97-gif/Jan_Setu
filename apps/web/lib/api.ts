const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/backend";
const SESSION = "jan-session";

export interface Ticket {
  id: string;
  category: string;
  severity: number;
  severity_label: string;
  status: string;
  ward_id: string;
  authority: string;
  description?: string;
  lat: number | null;
  lon: number | null;
  created_at: string;
}

type Session = { access_token: string; expires_in: number };

export function signOut() {
  sessionStorage.removeItem(SESSION);
  sessionStorage.removeItem("jan-expiry");
  window.dispatchEvent(new Event(SESSION));
}

export function sessionToken() {
  return sessionStorage.getItem(SESSION);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (typeof init.body === "string")
    headers.set("Content-Type", "application/json");
  const token = sessionToken();
  if (token && !path.startsWith("/api/auth/"))
    headers.set("Authorization", "Bearer " + token);
  let response: Response;
  try {
    response = await fetch(API_BASE + path, {
      ...init,
      headers,
      signal: AbortSignal.timeout(60000),
    });
  } catch {
    throw new Error(
      "Could not reach Jan Setu. Check your connection and try again.",
    );
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    if (response.status === 401 && token) signOut();
    const reason = Array.isArray(data?.detail)
      ? data.detail[0]?.msg
      : data?.detail;
    throw new Error(
      reason || data?.message || "Service unavailable. Please try again.",
    );
  }
  return data;
}

function multipartRequest<T>(path: string, body: FormData) {
  return request<T>(path, { method: "POST", body });
}

export const api = {
  auth: {
    async login(username: string, password: string, register: boolean) {
      const session = register
        ? await request<Session>("/api/auth/register", {
            method: "POST",
            body: JSON.stringify({ email: username, password }),
          })
        : await request<Session>("/api/auth/token", {
            method: "POST",
            body: new URLSearchParams({ username, password }),
          });
      sessionStorage.setItem(SESSION, session.access_token);
      sessionStorage.setItem(
        "jan-expiry",
        String(Date.now() + session.expires_in * 1000),
      );
      window.dispatchEvent(new Event(SESSION));
    },
  },
  health: () => request<{ status: string }>("/health"),

  policylens: {
    upload: (formData: FormData) =>
      multipartRequest<{ id: string; status: string; message: string }>(
        "/api/v1/policylens/documents",
        formData,
      ),
    list: () =>
      request<{ documents: unknown[] }>("/api/v1/policylens/documents"),
    getDocument: (id: string) =>
      request<Record<string, unknown>>(`/api/v1/policylens/documents/${id}`),
    getExplainer: (id: string, lang = "en", persona = "citizen") =>
      request<Record<string, unknown>>(
        `/api/v1/policylens/documents/${id}/explainer?lang=${lang}&persona=${persona}`,
      ),
    evaluate: (id: string, answers: Record<string, unknown>) =>
      request<Record<string, unknown>>(
        `/api/v1/policylens/documents/${id}/eligibility/evaluate`,
        {
          method: "POST",
          body: JSON.stringify({ answers }),
        },
      ),
    ask: (id: string, question: string, lang = "en") =>
      request<Record<string, unknown>>(
        `/api/v1/policylens/documents/${id}/qa`,
        {
          method: "POST",
          body: JSON.stringify({ question, lang }),
        },
      ),
  },

  fixmycity: {
    exportUrl: API_BASE + "/api/v1/fixmycity/export.csv",
    queue: () =>
      request<{ tickets: Ticket[] }>(
        "/api/v1/fixmycity/officer/queue?limit=100",
      ),
    createReport: (formData: FormData) =>
      multipartRequest<Record<string, unknown>>(
        "/api/v1/fixmycity/reports",
        formData,
      ),
    getTickets: (params?: string) =>
      request<{ tickets: Ticket[]; total: number }>(
        `/api/v1/fixmycity/tickets${params ? "?" + params : ""}`,
      ),
    getTicket: (id: string) =>
      request<Ticket>(`/api/v1/fixmycity/tickets/${encodeURIComponent(id)}`),
    updateStatus: (id: string, status: string) => {
      const form = new FormData();
      form.set("status", status);
      return multipartRequest(
        `/api/v1/fixmycity/tickets/${encodeURIComponent(id)}/status`,
        form,
      );
    },
    vote: (id: string) =>
      request<{ votes: number }>(`/api/v1/fixmycity/tickets/${id}/vote`, {
        method: "POST",
        body: "{}",
      }),
    getStats: () => request<Record<string, unknown>>("/api/v1/fixmycity/stats"),
  },

  servicebot: {
    listServices: () =>
      request<{ services: unknown[] }>("/api/v1/servicebot/services"),
    getService: (id: string) =>
      request<Record<string, unknown>>(`/api/v1/servicebot/services/${id}`),
    createRun: (body: {
      service_id: string;
      profile: Record<string, unknown>;
      consent_given: boolean;
      mock?: boolean;
    }) =>
      request<Record<string, unknown>>("/api/v1/servicebot/runs", {
        method: "POST",
        body: JSON.stringify(body),
      }),
    getRun: (id: string) =>
      request<Record<string, unknown>>(`/api/v1/servicebot/runs/${id}`),
    confirmHuman: (id: string, confirmed: boolean, note?: string) =>
      request<Record<string, unknown>>(
        `/api/v1/servicebot/runs/${id}/human-confirm`,
        {
          method: "POST",
          body: JSON.stringify({ confirmed, note }),
        },
      ),
    streamUrl: (runId: string) =>
      `${API_BASE}/api/v1/servicebot/runs/${runId}/stream`,
  },

  truthshield: {
    verifyText: (body: { text: string; source_url?: string }) =>
      request<Record<string, unknown>>("/api/v1/truthshield/verify/text", {
        method: "POST",
        body: JSON.stringify(body),
      }),
    verifyMedia: (formData: FormData) =>
      multipartRequest<Record<string, unknown>>(
        "/api/v1/truthshield/verify/media",
        formData,
      ),
    getProvenance: (claimId: string) =>
      request<Record<string, unknown>>(
        `/api/v1/truthshield/claims/${claimId}/provenance`,
      ),
  },
};
