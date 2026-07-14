import { useQuery } from "@tanstack/react-query";

import { RegressionClient, type ListRegressionsParams } from "@/services/regression-client";

export const regressionKeys = {
  all: ["regressions"] as const,
  list: (params: ListRegressionsParams) => ["regressions", "list", params] as const,
  detail: (comparisonId: string) => ["regressions", "detail", comparisonId] as const,
};

export function useRegressions(params: ListRegressionsParams = {}) {
  return useQuery({
    queryKey: regressionKeys.list(params),
    queryFn: () => RegressionClient.list(params),
    placeholderData: (previous) => previous,
  });
}

export function useRegression(comparisonId: string | undefined) {
  return useQuery({
    queryKey: regressionKeys.detail(comparisonId ?? ""),
    queryFn: () => RegressionClient.get(comparisonId as string),
    enabled: Boolean(comparisonId),
  });
}
