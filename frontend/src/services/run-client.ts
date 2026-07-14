import { apiFetch } from "@/services/api-client";
import type {
  PaginatedResponse,
  PredictionRecordResponse,
  RunDeleteResponse,
  RunDetail,
  RunSummary,
} from "@/types/api";

export interface ListRunsParams {
  task_name?: string;
  limit?: number;
  offset?: number;
}

/** Typed client for `/api/v1/runs`. */
export const RunClient = {
  list: (params: ListRunsParams = {}) =>
    apiFetch<PaginatedResponse<RunSummary>>("/api/v1/runs", { searchParams: params }),
  get: (runId: string) => apiFetch<RunDetail>(`/api/v1/runs/${encodeURIComponent(runId)}`),
  getPredictions: (runId: string) =>
    apiFetch<PredictionRecordResponse[]>(`/api/v1/runs/${encodeURIComponent(runId)}/predictions`),
  remove: (runId: string) =>
    apiFetch<RunDeleteResponse>(`/api/v1/runs/${encodeURIComponent(runId)}`, {
      method: "DELETE",
    }),
};
