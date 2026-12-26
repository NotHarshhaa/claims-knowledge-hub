import "server-only";
import { notFound, redirect } from "next/navigation";
import { cache } from "react";
import { getToken } from "@/lib/session";
import type {
  AnalysisDetail,
  AuditEntry,
  ClaimDetail,
  ClaimSummary,
  UserProfile,
} from "@/types/api";

const API_URL = (process.env.API_URL ?? "http://localhost:8000").replace(/\/$/, "");

/** An error whose message can be shown to the user. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

interface ValidationIssue {
  loc: (string | number)[];
  msg: string;
}

function readMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: string | ValidationIssue[] } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map(({ loc, msg }) => {
        const field = loc.slice(1).join(" ").replaceAll("_", " ");
        const text = msg.replace(/^Value error, /, "");
        return field ? `${field}: ${text}` : text;
      })
      .join(" ");
  }
  return `The server returned an error (${status}). Try again.`;
}

/** Call the API as the signed-in user. Returns the raw response. */
export async function apiRequest(path: string, init: RequestInit = {}): Promise<Response> {
  const token = await getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  try {
    return await fetch(`${API_URL}/api/v1${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError(503, "The claims service cannot be reached. Try again in a moment.");
  }
}

/** Call the API and parse the answer. Sends the user to sign in if the session has ended. */
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiRequest(path, init);
  if (response.status === 401) redirect("/login");
  if (!response.ok) {
    throw new ApiError(
      response.status,
      readMessage(await response.json().catch(() => null), response.status),
    );
  }
  return response.json() as Promise<T>;
}

async function orNotFound<T>(request: Promise<T>): Promise<T> {
  try {
    return await request;
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}

/** Shared by every component in one request, so the profile is only fetched once. */
export const getProfile = cache(() => api<UserProfile>("/auth/me"));

export const getClaims = (kind: "new" | "historical") =>
  api<ClaimSummary[]>(`/claims?kind=${kind}&limit=200`);

export const getClaim = cache((id: string) =>
  orNotFound(api<ClaimDetail>(`/claims/${encodeURIComponent(id)}`)),
);

export const getAnalysis = (id: string) =>
  orNotFound(api<AnalysisDetail>(`/analyses/${encodeURIComponent(id)}`));

export const getAuditEvents = (deniedOnly: boolean) =>
  api<AuditEntry[]>(`/audit?limit=200&denied_only=${deniedOnly}`);
