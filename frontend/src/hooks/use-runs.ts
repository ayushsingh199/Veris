import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { RunClient, type ListRunsParams } from "@/services/run-client";

export const runKeys = {
  all: ["runs"] as const,
  list: (params: ListRunsParams) => ["runs", "list", params] as const,
  detail: (runId: string) => ["runs", "detail", runId] as const,
  predictions: (runId: string) => ["runs", "predictions", runId] as const,
};

export function useRuns(params: ListRunsParams = {}) {
  return useQuery({
    queryKey: runKeys.list(params),
    queryFn: () => RunClient.list(params),
    placeholderData: (previous) => previous,
  });
}

export function useRun(runId: string | undefined) {
  return useQuery({
    queryKey: runKeys.detail(runId ?? ""),
    queryFn: () => RunClient.get(runId as string),
    enabled: Boolean(runId),
  });
}

export function useRunPredictions(runId: string | undefined) {
  return useQuery({
    queryKey: runKeys.predictions(runId ?? ""),
    queryFn: () => RunClient.getPredictions(runId as string),
    enabled: Boolean(runId),
  });
}

export function useDeleteRun() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (runId: string) => RunClient.remove(runId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: runKeys.all });
    },
  });
}
