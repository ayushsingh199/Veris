import { apiFetch } from "@/services/api-client";
import type { ConfigResponse } from "@/types/api";

/** Typed client for `/api/v1/config`. */
export const ConfigClient = {
  get: () => apiFetch<ConfigResponse>("/api/v1/config"),
};
