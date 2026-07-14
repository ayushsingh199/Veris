"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ActivityTimeline, type ActivityEvent } from "@/components/design-system/activity-timeline";
import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { RunStatusBadge } from "@/components/design-system/status-badge";
import { useRun, useRunPredictions } from "@/hooks/use-runs";
import { formatCost, formatDate, formatDuration } from "@/lib/format";
import { CircleCheck, CircleX, FileBarChart, FolderArchive, GitCompareArrows, Trash2 } from "lucide-react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { useDeleteRun } from "@/hooks/use-runs";
import { toast } from "sonner";

export default function RunDetailPage() {
  const params = useParams<{ runId: string }>();
  const router = useRouter();
  const runQuery = useRun(params.runId);
  const predictionsQuery = useRunPredictions(params.runId);
  const deleteRun = useDeleteRun();

  if (runQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (runQuery.error) {
    return <ErrorState error={runQuery.error} onRetry={() => runQuery.refetch()} />;
  }

  const run = runQuery.data;
  if (!run) return null;

  const stages: ActivityEvent[] = [
    {
      id: "load",
      timestamp: run.started_at,
      title: "Loaded prompt & dataset",
      icon: CircleCheck,
      tone: "success",
    },
    {
      id: "evaluate",
      timestamp: run.completed_at,
      title: `Evaluated ${run.total_records} records`,
      description: `${run.successful_predictions} succeeded, ${run.failed_predictions} failed`,
      icon: run.failed_predictions > 0 ? CircleX : CircleCheck,
      tone: run.failed_predictions > 0 ? "warning" : "success",
    },
    {
      id: "persist",
      timestamp: run.completed_at,
      title: "Persisted to storage",
      description: `Storage reference: ${run.artifact_dir}`,
      icon: FolderArchive,
      tone: "default",
    },
  ];

  function handleDelete() {
    if (!confirm(`Delete run ${run?.run_id}? This cannot be undone.`)) return;
    deleteRun.mutate(run!.run_id, {
      onSuccess: () => {
        toast.success("Run deleted");
        router.push("/runs");
      },
      onError: (error) => toast.error(error instanceof Error ? error.message : "Failed to delete run"),
    });
  }

  return (
    <div className="space-y-6">
      <PageHeader
        crumbs={[{ label: "Runs", href: "/runs" }, { label: run.run_id.slice(0, 8) }]}
        title={run.task_name}
        description={`${run.model} via ${run.provider}`}
        actions={
          <>
            <RunStatusBadge status={run.failed_predictions > 0 ? "failed" : "succeeded"} />
            <Button asChild variant="outline" size="sm" className="gap-1.5">
              <Link href={`/reports/${run.run_id}`}>
                <FileBarChart className="size-3.5" />
                Report
              </Link>
            </Button>
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-destructive hover:text-destructive"
              onClick={handleDelete}
              disabled={deleteRun.isPending}
            >
              <Trash2 className="size-3.5" />
              Delete
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Duration</p>
            <p className="text-lg font-semibold">
              {formatDuration(
                (new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000,
              )}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Records</p>
            <p className="text-lg font-semibold">{run.total_records}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Prompt / dataset</p>
            <p className="text-lg font-semibold">
              {run.prompt_version ?? "latest"} / {run.dataset_version ?? "all"}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Started</p>
            <p className="text-lg font-semibold">{formatDate(run.started_at)}</p>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="overview">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="predictions">Predictions</TabsTrigger>
          <TabsTrigger value="artifacts">Artifacts</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Metrics</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              {Object.entries(run.metric_values).map(([name, value]) => (
                <Badge key={name} variant="secondary" className="text-sm">
                  {name}: {name === "cost" ? formatCost(value) : value.toFixed(4)}
                </Badge>
              ))}
              {Object.keys(run.metric_values).length === 0 && (
                <p className="text-sm text-muted-foreground">No metrics recorded.</p>
              )}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base gap-2 flex items-center">
                <GitCompareArrows className="size-4" />
                Pipeline stages
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ActivityTimeline events={stages} />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="predictions">
          <Card>
            <CardContent className="pt-6">
              {predictionsQuery.isLoading && <Skeleton className="h-64 w-full" />}
              {predictionsQuery.error && (
                <ErrorState error={predictionsQuery.error} onRetry={() => predictionsQuery.refetch()} />
              )}
              {predictionsQuery.data && predictionsQuery.data.length === 0 && (
                <EmptyState icon={FileBarChart} title="No predictions recorded" />
              )}
              {predictionsQuery.data && predictionsQuery.data.length > 0 && (
                <Accordion type="single" collapsible className="w-full">
                  {predictionsQuery.data.map((prediction) => (
                    <AccordionItem key={prediction.record_id} value={prediction.record_id}>
                      <AccordionTrigger className="text-sm">
                        <span className="flex flex-1 items-center gap-2">
                          {prediction.error ? (
                            <CircleX className="size-4 text-destructive" />
                          ) : (
                            <CircleCheck className="size-4 text-emerald-500" />
                          )}
                          {prediction.record_id}
                        </span>
                      </AccordionTrigger>
                      <AccordionContent className="space-y-2 text-sm">
                        {prediction.error ? (
                          <p className="text-destructive">{prediction.error}</p>
                        ) : (
                          <>
                            <div>
                              <p className="font-medium text-muted-foreground">Expected</p>
                              <pre className="overflow-x-auto rounded-md bg-muted p-2 text-xs">
                                {JSON.stringify(prediction.expected_output, null, 2)}
                              </pre>
                            </div>
                            <div>
                              <p className="font-medium text-muted-foreground">Actual</p>
                              <pre className="overflow-x-auto rounded-md bg-muted p-2 text-xs">
                                {JSON.stringify(prediction.actual_output, null, 2)}
                              </pre>
                            </div>
                          </>
                        )}
                        <p className="text-xs text-muted-foreground">
                          {prediction.latency_ms?.toFixed(0) ?? "?"}ms ·{" "}
                          {prediction.total_tokens ?? "?"} tokens ·{" "}
                          {prediction.estimated_cost !== null
                            ? formatCost(prediction.estimated_cost)
                            : "—"}
                        </p>
                      </AccordionContent>
                    </AccordionItem>
                  ))}
                </Accordion>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="artifacts">
          <Card>
            <CardContent className="space-y-2 pt-6 text-sm">
              <div className="flex items-center gap-2">
                <FolderArchive className="size-4 text-muted-foreground" />
                <code className="rounded bg-muted px-1.5 py-0.5">{run.artifact_dir}</code>
              </div>
              <p className="text-muted-foreground">
                This run&apos;s canonical storage reference. Full per-record predictions are
                available in the Predictions tab; schema version {run.schema_version ?? "—"}.
              </p>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
