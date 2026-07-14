import { useQuery } from "@tanstack/react-query";

import { ReportClient } from "@/services/report-client";

export const reportKeys = {
  detail: (runId: string) => ["reports", "detail", runId] as const,
  html: (runId: string) => ["reports", "html", runId] as const,
};

export function useReport(runId: string | undefined) {
  return useQuery({
    queryKey: reportKeys.detail(runId ?? ""),
    queryFn: () => ReportClient.get(runId as string),
    enabled: Boolean(runId),
  });
}

export function useReportHtml(runId: string | undefined, enabled = true) {
  return useQuery({
    queryKey: reportKeys.html(runId ?? ""),
    queryFn: () => ReportClient.downloadHtml(runId as string),
    enabled: Boolean(runId) && enabled,
    staleTime: 5 * 60_000,
  });
}
