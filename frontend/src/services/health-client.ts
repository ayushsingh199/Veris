import { apiFetch } from "@/services/api-client";
import type { HealthResponse, ReadyResponse, VersionResponse } from "@/types/api";

/** Typed client for `/api/v1/{health,ready,version}`. */
export const HealthClient = {
  getHealth: () => apiFetch<HealthResponse>("/api/v1/health"),
  getReady: () => apiFetch<ReadyResponse>("/api/v1/ready"),
  getVersion: () => apiFetch<VersionResponse>("/api/v1/version"),
};
