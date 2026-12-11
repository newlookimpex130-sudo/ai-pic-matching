import type {
  AuthStatus,
  DriveFolder,
  DriveImage,
  Match,
  Paginated,
  PeopleCluster,
  ScanProgress,
  SelfieResult,
} from "./types";

export const API_BASE = "/api/v1";

let csrfToken: string | null = null;

async function ensureCsrf(): Promise<string> {
  if (csrfToken) return csrfToken;
  const res = await fetch(`${API_BASE}/csrf`, { credentials: "include", cache: "no-store" });
  if (!res.ok) throw new Error("Unable to establish a secure session.");
  const data = (await res.json()) as { csrf_token: string };
  csrfToken = data.csrf_token;
  return csrfToken;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-CSRF-Token", await ensureCsrf());
  }
  const readOnly = method === "GET" || method === "HEAD" || method === "OPTIONS";
  let res: Response;
  let attempt = 0;
  while (true) {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      method,
      headers,
      credentials: "include",
      cache: "no-store",
    });
    attempt += 1;
    if (!readOnly || ![502, 503, 504].includes(res.status) || attempt >= 3) break;
    await new Promise((resolve) => window.setTimeout(resolve, attempt * 500));
  }
  if (!res.ok) {
    const safeRoute = path.split("?")[0].split("#")[0];
    const requestContext = `Request failed (${res.status}) ${method} ${safeRoute}`;
    let serverDetail = "";
    try {
      const body = await res.json();
      if (body?.detail) serverDetail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* non-JSON error */
    }
    throw new Error(serverDetail ? `${requestContext}: ${serverDetail}` : requestContext);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  csrf: () => apiFetch<{ csrf_token: string }>("/csrf"),
  authStatus: () => apiFetch<AuthStatus>("/auth/status"),
  disconnect: () => apiFetch<{ disconnected: boolean }>("/auth/disconnect", { method: "POST" }),

  validateFolder: (link: string) =>
    apiFetch<{ id: string; name: string; mimeType: string }>("/drive/folders/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ link }),
    }),
  folders: (parentId?: string | null, pageToken?: string | null) =>
    apiFetch<Paginated<DriveFolder>>(
      `/drive/folders?parent_id=${encodeURIComponent(parentId || "root")}${pageToken ? `&page_token=${encodeURIComponent(pageToken)}` : ""}`,
    ),
  images: (folderId: string, pageToken?: string | null) =>
    apiFetch<Paginated<DriveImage>>(
      `/drive/folders/${encodeURIComponent(folderId)}/images${pageToken ? `?page_token=${encodeURIComponent(pageToken)}` : ""}`,
    ),

  uploadSelfie: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return apiFetch<SelfieResult>("/selfie", { method: "POST", body: form });
  },
  deleteSelfie: (id: string) => apiFetch<void>(`/selfie/${encodeURIComponent(id)}`, { method: "DELETE" }),

  startScan: (folderId: string, selfieId: string) =>
    apiFetch<{ job_id: string }>("/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ folder_id: folderId, selfie_id: selfieId }),
    }),
  scan: (jobId: string) => apiFetch<ScanProgress>(`/scan/${encodeURIComponent(jobId)}`),
  cancelScan: (jobId: string) => apiFetch<{ job_id: string; state: string }>(`/scan/${encodeURIComponent(jobId)}/cancel`, { method: "POST" }),
  retryScan: (jobId: string) => apiFetch<{ job_id: string; state: string }>(`/scan/${encodeURIComponent(jobId)}/retry`, { method: "POST" }),

  people: (jobId: string) => apiFetch<{ items: PeopleCluster[]; total: number }>(`/scan/${encodeURIComponent(jobId)}/people`),
  renamePerson: (jobId: string, clusterId: string, name: string) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/rename`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) }),
  mergePerson: (jobId: string, clusterId: string, targetId: string) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/merge`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ target_id: targetId }) }),
  splitPerson: (jobId: string, clusterId: string, memberIndices: number[]) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/split`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ member_indices: memberIndices }) }),
  removePersonMember: (jobId: string, clusterId: string, memberIndex: number) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/member/${memberIndex}/remove`, { method: "POST" }),
  excludePersonMember: (jobId: string, clusterId: string, memberIndex: number) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/member/${memberIndex}/exclude`, { method: "POST" }),
  assignPersonMember: (jobId: string, clusterId: string, memberIndex: number, targetId: string) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/member/${memberIndex}/assign`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ target_id: targetId }) }),
  removePersonCluster: (jobId: string, clusterId: string) =>
    apiFetch(`/scan/${encodeURIComponent(jobId)}/people/${encodeURIComponent(clusterId)}/remove`, { method: "POST" }),
  undoPeopleCorrection: (jobId: string) => apiFetch(`/scan/${encodeURIComponent(jobId)}/people/undo`, { method: "POST" }),

  results: (jobId: string, params: { limit?: number; offset?: number; dateFrom?: string; dateTo?: string } = {}) => {
    const q = new URLSearchParams();
    if (params.limit) q.set("limit", String(params.limit));
    if (params.offset) q.set("offset", String(params.offset));
    if (params.dateFrom) q.set("date_from", params.dateFrom);
    if (params.dateTo) q.set("date_to", params.dateTo);
    return apiFetch<Paginated<Match>>(`/scan/${encodeURIComponent(jobId)}/results?${q.toString()}`);
  },
  reviewMatch: (matchId: string, status: "confirmed" | "dismissed") =>
    apiFetch<{ id: string; review_status: string }>(`/results/${encodeURIComponent(matchId)}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),
};

export const imageUrl = (path: string) => `${API_BASE}${path}`;
