import { API_BASE_URL, API_KEY_STORAGE_KEY } from "@/lib/constants";
import { apiFetch } from "@/services/api-client";
import type { ReportResponse } from "@/types/api";

/** Typed client for `/api/v1/reports`. */
export const ReportClient = {
  get: (runId: string) => apiFetch<ReportResponse>(`/api/v1/reports/${encodeURIComponent(runId)}`),

  /** Fetch the rendered HTML document as text, for inline/fullscreen preview. */
  downloadHtml: async (runId: string): Promise<string> => {
    const apiKey =
      typeof window === "undefined" ? null : window.localStorage.getItem(API_KEY_STORAGE_KEY);
    const response = await fetch(
      `${API_BASE_URL}/api/v1/reports/${encodeURIComponent(runId)}/download`,
      { headers: apiKey ? { "X-API-Key": apiKey } : undefined },
    );
    if (!response.ok) {
      throw new Error(`Failed to download report: ${response.status}`);
    }
    return response.text();
  },

  /** The absolute URL a plain `<a download>` or new tab can use directly. */
  downloadUrl: (runId: string): string =>
    `${API_BASE_URL}/api/v1/reports/${encodeURIComponent(runId)}/download`,
};
