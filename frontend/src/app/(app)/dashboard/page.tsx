"use client";

import {
  Activity,
  BadgeCheck,
  Clock,
  Coins,
  Gauge,
  GitCompareArrows,
  Target,
} from "lucide-react";
import Link from "next/link";
import { useMemo } from "react";

import { ActivityTimeline, type ActivityEvent } from "@/components/design-system/activity-timeline";
import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { MetricCard } from "@/components/design-system/metric-card";
import { PageHeader } from "@/components/design-system/page-header";
import { SeverityBadge } from "@/components/design-system/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { TrendChart } from "@/components/charts/trend-chart";
import { useRegressions } from "@/hooks/use-regressions";
import { useRuns } from "@/hooks/use-runs";
import { formatCost, formatDuration, formatPercent } from "@/lib/format";
import { average, metricValues, mostCommonTaskName, percentChange } from "@/lib/metrics";
import type { Severity } from "@/types/api";

const RECENT_LIMIT = 50;

export default function DashboardPage() {
  const runsQuery = useRuns({ limit: RECENT_LIMIT });
  const regressionsQuery = useRegressions({ limit: RECENT_LIMIT });

  const runs = useMemo(() => runsQuery.data?.items ?? [], [runsQuery.data]);
  const regressions = useMemo(
    () => regressionsQuery.data?.items ?? [],
    [regressionsQuery.data],
  );

  const activeRegressions = regressions.filter((r) => r.overall_severity !== "PASS");
  const passRate =
    regressions.length > 0
      ? regressions.filter((r) => r.overall_severity === "PASS").length / regressions.length
      : undefined;

  const accuracy = average(metricValues(runs, "accuracy"));
  const latency = average(metricValues(runs, "latency"));
  const cost = average(metricValues(runs, "cost"));

  const trendTaskName = useMemo(() => mostCommonTaskName(runs), [runs]);
  const trendRuns = useMemo(
    () => runs.filter((run) => run.task_name === trendTaskName),
    [runs, trendTaskName],
  );

  const timelineEvents: ActivityEvent[] = useMemo(() => {
    const runEvents: ActivityEvent[] = runs.slice(0, 8).map((run) => ({
      id: `run-${run.run_id}`,
      timestamp: run.completed_at,
      title: `${run.task_name} evaluated with ${run.model}`,
      description: `${run.successful_predictions}/${run.total_records} predictions succeeded`,
      icon: Gauge,
      tone: run.failed_predictions > 0 ? "warning" : "success",
    }));
    const regressionEvents: ActivityEvent[] = regressions.slice(0, 8).map((regression) => ({
      id: `regression-${regression.comparison_id}`,
      timestamp: regression.compared_at,
      title: `Comparison flagged ${regression.overall_severity.toLowerCase()}`,
      description: `${regression.task_name}: ${regression.rules_failed} rule(s) failed`,
      icon: GitCompareArrows,
      tone:
        regression.overall_severity === "CRITICAL"
          ? "danger"
          : regression.overall_severity === "WARNING"
            ? "warning"
            : "success",
    }));
    return [...runEvents, ...regressionEvents]
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
      .slice(0, 10);
  }, [runs, regressions]);

  const isLoading = runsQuery.isLoading || regressionsQuery.isLoading;
  const error = runsQuery.error ?? regressionsQuery.error;

  if (error) {
    return (
      <ErrorState
        error={error}
        onRetry={() => {
          runsQuery.refetch();
          regressionsQuery.refetch();
        }}
      />
    );
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Dashboard"
        description="A live snapshot of every evaluation, regression, and alert across Veris."
      />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-6">
        <MetricCard
          label="Total evaluations"
          value={runsQuery.data ? String(runsQuery.data.total) : "—"}
          icon={Activity}
          isLoading={isLoading}
        />
        <MetricCard
          label="Pass rate"
          value={passRate !== undefined ? formatPercent(passRate) : "—"}
          icon={BadgeCheck}
          delta={passRate !== undefined ? passRate * 100 - 50 : undefined}
          isLoading={isLoading}
        />
        <MetricCard
          label="Accuracy"
          value={accuracy !== undefined ? formatPercent(accuracy) : "—"}
          icon={Target}
          delta={percentChange(runs, "accuracy")}
          isLoading={isLoading}
        />
        <MetricCard
          label="Avg latency"
          value={latency !== undefined ? formatDuration(latency / 1000) : "—"}
          icon={Clock}
          delta={percentChange(runs, "latency")}
          trendIsGood={false}
          isLoading={isLoading}
        />
        <MetricCard
          label="Avg cost / run"
          value={cost !== undefined ? formatCost(cost) : "—"}
          icon={Coins}
          delta={percentChange(runs, "cost")}
          trendIsGood={false}
          isLoading={isLoading}
        />
        <MetricCard
          label="Active regressions"
          value={String(activeRegressions.length)}
          icon={GitCompareArrows}
          isLoading={isLoading}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">
              Accuracy trend{trendTaskName ? ` — ${trendTaskName}` : ""}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <Skeleton className="h-70 w-full" />
            ) : (
              <TrendChart runs={trendRuns} metricName="accuracy" />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Activity</CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            ) : timelineEvents.length === 0 ? (
              <EmptyState icon={Activity} title="No activity yet" />
            ) : (
              <ActivityTimeline events={timelineEvents} />
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-base">Recent runs</CardTitle>
            <Button asChild variant="ghost" size="sm">
              <Link href="/runs">View all</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-1">
            {isLoading && <Skeleton className="h-40 w-full" />}
            {!isLoading && runs.length === 0 && (
              <EmptyState icon={Gauge} title="No runs yet" description="Trigger an evaluation to see it here." />
            )}
            {runs.slice(0, 6).map((run) => (
              <Link
                key={run.run_id}
                href={`/runs/${run.run_id}`}
                className="flex items-center justify-between rounded-lg px-2 py-2 text-sm transition-colors hover:bg-muted"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium">{run.task_name}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {run.model} · {run.run_id.slice(0, 8)}
                  </p>
                </div>
                <span className="shrink-0 text-xs text-muted-foreground">
                  {run.successful_predictions}/{run.total_records}
                </span>
              </Link>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-base">Recent alerts</CardTitle>
            <Button asChild variant="ghost" size="sm">
              <Link href="/regressions">View all</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-1">
            {isLoading && <Skeleton className="h-40 w-full" />}
            {!isLoading && activeRegressions.length === 0 && (
              <EmptyState
                icon={BadgeCheck}
                title="No active regressions"
                description="Every recent comparison passed."
              />
            )}
            {activeRegressions.slice(0, 6).map((regression) => (
              <Link
                key={regression.comparison_id}
                href={`/regressions/${regression.comparison_id}`}
                className="flex items-center justify-between rounded-lg px-2 py-2 text-sm transition-colors hover:bg-muted"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium">{regression.task_name}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {regression.rules_failed} rule(s) failed
                  </p>
                </div>
                <SeverityBadge severity={regression.overall_severity as Severity} />
              </Link>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
