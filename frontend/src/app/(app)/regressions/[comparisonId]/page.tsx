"use client";

import { useParams } from "next/navigation";
import { useMemo } from "react";
import { AlertTriangle, CheckCircle2, Gauge } from "lucide-react";

import { MetricComparisonChart } from "@/components/charts/metric-comparison-chart";
import { TextDiff } from "@/components/diff/text-diff";
import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { SeverityBadge } from "@/components/design-system/status-badge";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useRegression } from "@/hooks/use-regressions";
import { useRunPredictions } from "@/hooks/use-runs";
import { formatCost, formatDate } from "@/lib/format";
import type { PredictionRecordResponse, Severity } from "@/types/api";

function recordMap(predictions: PredictionRecordResponse[] | undefined) {
  return new Map((predictions ?? []).map((prediction) => [prediction.record_id, prediction]));
}

export default function RegressionDetailPage() {
  const params = useParams<{ comparisonId: string }>();
  const regressionQuery = useRegression(params.comparisonId);
  const regression = regressionQuery.data;

  const baselineQuery = useRunPredictions(regression?.baseline_run_id);
  const candidateQuery = useRunPredictions(regression?.candidate_run_id);

  const baselineMap = useMemo(() => recordMap(baselineQuery.data), [baselineQuery.data]);
  const candidateMap = useMemo(() => recordMap(candidateQuery.data), [candidateQuery.data]);

  if (regressionQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  if (regressionQuery.error) {
    return <ErrorState error={regressionQuery.error} onRetry={() => regressionQuery.refetch()} />;
  }

  if (!regression) return null;

  const changedRecordIds = [
    ...new Set([...regression.new_failures, ...regression.resolved_failures]),
  ];
  const predictionsLoading = baselineQuery.isLoading || candidateQuery.isLoading;

  return (
    <div className="space-y-6">
      <PageHeader
        crumbs={[{ label: "Regressions", href: "/regressions" }]}
        title={`${regression.task_name} comparison`}
        description={`${regression.baseline_run_id.slice(0, 8)} → ${regression.candidate_run_id.slice(0, 8)}`}
        actions={<SeverityBadge severity={regression.overall_severity as Severity} className="text-sm" />}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Rules passed</p>
            <p className="text-lg font-semibold text-emerald-600 dark:text-emerald-400">
              {regression.rules_passed}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Rules failed</p>
            <p className="text-lg font-semibold text-rose-600 dark:text-rose-400">
              {regression.rules_failed}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Regression score</p>
            <p className="text-lg font-semibold">
              {(regression.overall_regression_score * 100).toFixed(1)}%
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Compared</p>
            <p className="text-lg font-semibold">{formatDate(regression.compared_at)}</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Metric changes</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {Object.keys(regression.metric_deltas).length === 0 ? (
            <p className="text-sm text-muted-foreground">No overlapping metrics between runs.</p>
          ) : (
            <>
              <MetricComparisonChart deltas={regression.metric_deltas} />
              <div className="flex flex-wrap gap-2">
                {Object.values(regression.metric_deltas).map((delta) => (
                  <Badge
                    key={delta.metric_name}
                    variant="outline"
                    className={
                      delta.delta < 0
                        ? "border-rose-500/20 bg-rose-500/10 text-rose-600 dark:text-rose-400"
                        : delta.delta > 0
                          ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
                          : ""
                    }
                  >
                    {delta.metric_name}: {delta.baseline_value.toFixed(4)} →{" "}
                    {delta.candidate_value.toFixed(4)} ({delta.delta >= 0 ? "+" : ""}
                    {delta.delta.toFixed(4)})
                  </Badge>
                ))}
              </div>
            </>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Side-by-side output diff</CardTitle>
        </CardHeader>
        <CardContent>
          {predictionsLoading && <Skeleton className="h-48 w-full" />}
          {!predictionsLoading && changedRecordIds.length === 0 && (
            <EmptyState
              icon={CheckCircle2}
              title="No output changes"
              description="No records newly failed or newly passed between these two runs."
            />
          )}
          {!predictionsLoading && changedRecordIds.length > 0 && (
            <div className="space-y-4">
              {changedRecordIds.map((recordId) => {
                const baseline = baselineMap.get(recordId);
                const candidate = candidateMap.get(recordId);
                const isNewFailure = regression.new_failures.includes(recordId);
                const oldText = JSON.stringify(baseline?.actual_output ?? {}, null, 2);
                const newText = JSON.stringify(candidate?.actual_output ?? {}, null, 2);
                return (
                  <div key={recordId} className="rounded-xl border border-border p-4">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 font-mono text-xs text-muted-foreground">
                        <Gauge className="size-3.5" />
                        {recordId}
                      </span>
                      <Badge
                        variant="outline"
                        className={
                          isNewFailure
                            ? "border-rose-500/20 bg-rose-500/10 text-rose-600 dark:text-rose-400"
                            : "border-emerald-500/20 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
                        }
                      >
                        {isNewFailure ? (
                          <AlertTriangle className="size-3" />
                        ) : (
                          <CheckCircle2 className="size-3" />
                        )}
                        {isNewFailure ? "Newly failed" : "Newly resolved"}
                      </Badge>
                    </div>
                    <div className="grid gap-3 md:grid-cols-2">
                      <div>
                        <p className="mb-1 text-xs font-medium text-muted-foreground">
                          Baseline output
                        </p>
                        <pre className="overflow-x-auto rounded-md bg-muted p-2 text-xs">
                          <TextDiff oldText={oldText} newText={newText} side="old" />
                        </pre>
                        {baseline && (
                          <p className="mt-1 text-xs text-muted-foreground">
                            {baseline.latency_ms?.toFixed(0)}ms ·{" "}
                            {baseline.estimated_cost !== null
                              ? formatCost(baseline.estimated_cost)
                              : "—"}
                          </p>
                        )}
                      </div>
                      <div>
                        <p className="mb-1 text-xs font-medium text-muted-foreground">
                          Candidate output
                        </p>
                        <pre className="overflow-x-auto rounded-md bg-muted p-2 text-xs">
                          <TextDiff oldText={oldText} newText={newText} side="new" />
                        </pre>
                        {candidate && (
                          <p className="mt-1 text-xs text-muted-foreground">
                            {candidate.latency_ms?.toFixed(0)}ms ·{" "}
                            {candidate.estimated_cost !== null
                              ? formatCost(candidate.estimated_cost)
                              : "—"}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
