const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
const TOKEN_KEY = "docassist_token";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export type Role = "admin" | "editor" | "viewer";
export type Me = { id: number; username: string; role: Role };
export type ToolCall = { name: string; args: Record<string, unknown> };
export type AskResult = { answer: string; tool_calls: ToolCall[]; trace_id: string };

export function getToken(): string | null {
  if (typeof window === "undefined") return null; // no browser storage on the server
  return sessionStorage.getItem(TOKEN_KEY);
}

export function clearToken(): void {
  sessionStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    // The request never reached the API: offline, or the free server is asleep.
    throw new ApiError(
      0,
      "The server is waking up. Free hosting sleeps when nobody uses it, so this takes about a minute. Please try again shortly.",
    );
  }
  if (response.status === 401) clearToken(); // expired or invalid: forget it

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail) && typeof body.detail[0]?.msg === "string") message = body.detail[0].msg;
    } catch {
      // the error body wasn't JSON; keep the generic message
    }
    throw new ApiError(response.status, message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function login(username: string, password: string): Promise<void> {
  const data = await request<{ access_token: string }>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username, password }),
  });
  sessionStorage.setItem(TOKEN_KEY, data.access_token);
}


export const registerUser = (username: string, password: string) =>
  request<Me>("/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

export const getMe = () => request<Me>("/auth/me");

export const ask = (question: string) =>
  request<AskResult>("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });


// ---------- Part 9D ----------

const JSON_HEADERS = { "Content-Type": "application/json" };

export type DocumentItem = { id: number; filename: string };
export type Usage = { used: number; limit: number; left: number; unlimited: boolean };
export type Memory = { id: number; text: string; created_at: string };
export type TraceSummary = {
  id: string;
  started_at: string;
  outcome: string;
  duration_ms: number;
  llm_calls: number;
  tool_calls: number;
  question: string;
  rating: number;
};
export type TraceStep = { seq: number; kind: string; name: string; ms: number; ok: boolean };
export type TraceDetail = {
  id: string;
  outcome: string;
  question: string;
  answer: string;
  duration_ms: number;
  steps: TraceStep[];
  feedback: { rating: number; comment: string }[];
};

export const listDocuments = () => request<DocumentItem[]>("/documents");

export function uploadDocument(file: File, shared: boolean) {
  const body = new FormData();
  body.append("file", file);
  // No Content-Type header: the browser sets it, with the multipart boundary.
  return request<DocumentItem>(`/documents?shared=${shared}`, { method: "POST", body });
}

export const getUsage = () => request<Usage>("/usage");

export const sendFeedback = (traceId: string, rating: 1 | -1, comment = "") =>
  request<{ status: string }>("/feedback", {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ trace_id: traceId, rating, comment }),
  });

export const listMemories = () => request<Memory[]>("/memories");

export const addMemory = (text: string) =>
  request<{ id: number; text: string }>("/memories", {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ text }),
  });

export const deleteMemory = (id: number) => request<void>(`/memories/${id}`, { method: "DELETE" });

export const listTraces = (limit = 20) => request<TraceSummary[]>(`/admin/traces?limit=${limit}`);

export const getTrace = (id: string) => request<TraceDetail>(`/admin/traces/${encodeURIComponent(id)}`);