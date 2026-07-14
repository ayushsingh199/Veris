import { apiFetch } from "@/services/api-client";
import type { PaginatedResponse, RegressionDetail, RegressionSummary } from "@/types/api";

export interface ListRegressionsParams {
  task_name?: string;
  severity?: string;
  limit?: number;
  offset?: number;
}

/** Typed client for `/api/v1/regressions`. */
export const RegressionClient = {
  list: (params: ListRegressionsParams = {}) =>
    apiFetch<PaginatedResponse<RegressionSummary>>("/api/v1/regressions", {
      searchParams: params,
    }),
  get: (comparisonId: string) =>
    apiFetch<RegressionDetail>(`/api/v1/regressions/${encodeURIComponent(comparisonId)}`),
};
