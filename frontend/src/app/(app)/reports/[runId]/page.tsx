"use client";

import { Download, Expand, Shrink } from "lucide-react";
import { useParams } from "next/navigation";
import { useState } from "react";

import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useReport, useReportHtml } from "@/hooks/use-reports";
import { ReportClient } from "@/services/report-client";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";

export default function ReportDetailPage() {
  const params = useParams<{ runId: string }>();
  const [fullscreen, setFullscreen] = useState(false);

  const reportQuery = useReport(params.runId);
  const htmlQuery = useReportHtml(params.runId);

  if (reportQuery.error) {
    return <ErrorState error={reportQuery.error} onRetry={() => reportQuery.refetch()} />;
  }

  return (
    <div className={cn("space-y-6", fullscreen && "fixed inset-0 z-50 bg-background p-6")}>
      <PageHeader
        crumbs={fullscreen ? [] : [{ label: "Reports", href: "/reports" }]}
        title={`Report — ${params.runId.slice(0, 12)}`}
        description={
          reportQuery.data
            ? `Generated ${formatDate(reportQuery.data.generated_at)} · ${reportQuery.data.chart_count} charts`
            : undefined
        }
        actions={
          <>
            {reportQuery.data?.included_sections.map((section) => (
              <Badge key={section} variant="outline" className="hidden sm:inline-flex">
                {section}
              </Badge>
            ))}
            <Button variant="outline" size="sm" onClick={() => setFullscreen((value) => !value)} className="gap-1.5">
              {fullscreen ? <Shrink className="size-3.5" /> : <Expand className="size-3.5" />}
              {fullscreen ? "Exit fullscreen" : "Fullscreen"}
            </Button>
            <Button asChild size="sm" className="gap-1.5">
              <a href={ReportClient.downloadUrl(params.runId)} download={`${params.runId}.html`}>
                <Download className="size-3.5" />
                Download
              </a>
            </Button>
          </>
        }
      />

      <div className={cn("overflow-hidden rounded-xl border border-border bg-white", !fullscreen && "h-[75vh]", fullscreen && "h-[calc(100vh-8rem)]")}>
        {htmlQuery.isLoading && <Skeleton className="h-full w-full" />}
        {htmlQuery.error && <ErrorState error={htmlQuery.error} onRetry={() => htmlQuery.refetch()} />}
        {htmlQuery.data && (
          <iframe
            title={`Report for run ${params.runId}`}
            srcDoc={htmlQuery.data}
            className="h-full w-full"
            sandbox="allow-scripts allow-same-origin"
          />
        )}
      </div>
    </div>
  );
}
