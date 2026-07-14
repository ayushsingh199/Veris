"use client";

import type { Data } from "plotly.js";
import { useMemo } from "react";

import { PlotlyChart } from "@/components/charts/plotly-chart";
import { EmptyState } from "@/components/design-system/empty-state";
import { TrendingUp } from "lucide-react";
import type { RunSummary } from "@/types/api";

export interface TrendChartProps {
  runs: RunSummary[];
  metricName: string;
  color?: string;
  height?: number;
}

/** A time-series line chart of one metric across a task's run history. */
export function TrendChart({ runs, metricName, color = "#7c5cff", height = 280 }: TrendChartProps) {
  const points = useMemo(
    () =>
      [...runs]
        .filter((run) => metricName in run.metric_values)
        .sort((a, b) => new Date(a.started_at).getTime() - new Date(b.started_at).getTime()),
    [runs, metricName],
  );

  if (points.length === 0) {
    return (
      <EmptyState
        icon={TrendingUp}
        title="No trend data yet"
        description={`No runs report the '${metricName}' metric yet.`}
      />
    );
  }

  const trace: Data = {
    type: "scatter",
    mode: "lines+markers",
    x: points.map((run) => run.started_at),
    y: points.map((run) => run.metric_values[metricName]),
    line: { color, shape: "spline", width: 2.5 },
    marker: { color, size: 6 },
    hovertemplate: `%{x|%b %d, %H:%M}<br><b>${metricName}</b>: %{y:.4f}<extra></extra>`,
  };

  return <PlotlyChart data={[trace]} height={height} />;
}
