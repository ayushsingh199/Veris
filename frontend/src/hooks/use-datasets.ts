import { useQuery } from "@tanstack/react-query";

import { DatasetClient, type ListDatasetRecordsParams } from "@/services/dataset-client";

export const datasetKeys = {
  records: (params: ListDatasetRecordsParams) => ["datasets", "records", params] as const,
  record: (recordId: string) => ["datasets", "record", recordId] as const,
  statistics: ["datasets", "statistics"] as const,
};

export function useDatasetRecords(params: ListDatasetRecordsParams = {}) {
  return useQuery({
    queryKey: datasetKeys.records(params),
    queryFn: () => DatasetClient.listRecords(params),
    placeholderData: (previous) => previous,
  });
}

export function useDatasetRecord(recordId: string | undefined) {
  return useQuery({
    queryKey: datasetKeys.record(recordId ?? ""),
    queryFn: () => DatasetClient.getRecord(recordId as string),
    enabled: Boolean(recordId),
  });
}

export function useDatasetStatistics() {
  return useQuery({
    queryKey: datasetKeys.statistics,
    queryFn: DatasetClient.getStatistics,
  });
}
