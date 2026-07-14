import { apiFetch } from "@/services/api-client";
import type { PromptDetail, PromptSummary } from "@/types/api";

/** Typed client for `/api/v1/prompts`. */
export const PromptClient = {
  list: () => apiFetch<PromptSummary[]>("/api/v1/prompts"),
  get: (version: string) =>
    apiFetch<PromptDetail>(`/api/v1/prompts/${encodeURIComponent(version)}`),
};
