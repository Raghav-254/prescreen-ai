import type {
  Campaign,
  CampaignSummary,
  CandidateDetail,
  CandidateListItem,
  CandidateState,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

class ApiError extends Error {
  constructor(public status: number, message: string, public details?: unknown) {
    super(message);
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let body: any = {};
    try {
      body = await res.json();
    } catch {
      // ignore
    }
    const message = body?.error?.message || body?.detail || `HTTP ${res.status}`;
    throw new ApiError(res.status, message, body);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  listCampaigns: (): Promise<CampaignSummary[]> =>
    fetch(`${API_BASE}/campaigns`).then((r) => handle(r)),

  getCampaign: (id: string): Promise<Campaign> =>
    fetch(`${API_BASE}/campaigns/${id}`).then((r) => handle(r)),

  createCampaign: (payload: Omit<Campaign, "id" | "created_at" | "updated_at">): Promise<Campaign> =>
    fetch(`${API_BASE}/campaigns`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => handle(r)),

  listCandidates: (campaignId: string, state?: CandidateState): Promise<CandidateListItem[]> => {
    const qs = state ? `?state=${state}` : "";
    return fetch(`${API_BASE}/campaigns/${campaignId}/candidates${qs}`).then((r) => handle(r));
  },

  getCandidate: (id: string): Promise<CandidateDetail> =>
    fetch(`${API_BASE}/candidates/${id}`).then((r) => handle(r)),

  addCandidate: (
    campaignId: string,
    payload: { name: string; phone: string; resume_link?: string }
  ): Promise<{ id: string; state: string }> =>
    fetch(`${API_BASE}/campaigns/${campaignId}/candidates`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => handle(r)),

  addCandidatesCsv: (campaignId: string, file: File): Promise<{ accepted: any[]; rejected: any[] }> => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`${API_BASE}/campaigns/${campaignId}/candidates/csv`, {
      method: "POST",
      body: form,
    }).then((r) => handle(r));
  },

  triggerCall: (candidateId: string): Promise<{ call_id: string; bolna_call_id: string; state: string }> =>
    fetch(`${API_BASE}/candidates/${candidateId}/call`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    }).then((r) => handle(r)),

  recordDecision: (
    candidateId: string,
    payload: { decision: "advance" | "reject"; note?: string }
  ): Promise<CandidateDetail> =>
    fetch(`${API_BASE}/candidates/${candidateId}/decision`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => handle(r)),
};

export { ApiError };
