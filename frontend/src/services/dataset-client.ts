import { apiFetch } from "@/services/api-client";
import type { DatasetRecordResponse, DatasetStatisticsResponse, PaginatedResponse } from "@/types/api";

export interface ListDatasetRecordsParams {
  tag?: string;
  difficulty?: string;
  search?: string;
  limit?: number;
  offset?: number;
}

/** Typed client for `/api/v1/datasets`. */
export const DatasetClient = {
  listRecords: (params: ListDatasetRecordsParams = {}) =>
    apiFetch<PaginatedResponse<DatasetRecordResponse>>("/api/v1/datasets/records", {
      searchParams: params,
    }),
  getRecord: (recordId: string) =>
    apiFetch<DatasetRecordResponse>(`/api/v1/datasets/records/${encodeURIComponent(recordId)}`),
  getStatistics: () => apiFetch<DatasetStatisticsResponse>("/api/v1/datasets/statistics"),
};
