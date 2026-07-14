import { API_BASE_URL, API_KEY_STORAGE_KEY } from "@/lib/constants";
import type { ErrorResponse } from "@/types/api";

/** Thrown for any non-2xx response. Carries the parsed `ErrorResponse` body when available. */
export class ApiError extends Error {
  readonly status: number;
  readonly errorCode: string;
  readonly requestId: string | null;
  readonly details: Record<string, unknown>;

  constructor(status: number, body: ErrorResponse | null) {
    super(body?.message ?? `Request failed with status ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = body?.error_code ?? "unknown_error";
    this.requestId = body?.request_id ?? null;
    this.details = body?.details ?? {};
  }
}

function getStoredApiKey(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(API_KEY_STORAGE_KEY);
}

/** Any plain object of primitive query-param values — call sites pass their own typed param interfaces. */
export type SearchParams = object;

export interface RequestOptions {
  method?: "GET" | "POST" | "DELETE" | "PUT" | "PATCH";
  body?: unknown;
  searchParams?: SearchParams;
  signal?: AbortSignal;
}

function buildUrl(path: string, searchParams?: SearchParams): string {
  const url = new URL(`${API_BASE_URL}${path}`);
  if (searchParams) {
    for (const [key, value] of Object.entries(searchParams)) {
      if (value !== undefined && value !== null && value !== "") {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

/**
 * The single place every HTTP request to the Veris API is made from.
 *
 * Components never call `fetch()` directly — they consume hooks, which
 * consume the typed clients in this directory, which all funnel through
 * this function. Centralizing it here is what makes auth-header
 * injection, error shaping, and a future base-URL change a one-file edit.
 */
export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, searchParams, signal } = options;
  const headers: Record<string, string> = { Accept: "application/json" };
  const apiKey = getStoredApiKey();
  if (apiKey) headers["X-API-Key"] = apiKey;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(buildUrl(path, searchParams), {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const json = text ? (JSON.parse(text) as unknown) : null;

  if (!response.ok) {
    throw new ApiError(response.status, json as ErrorResponse | null);
  }

  return json as T;
}
