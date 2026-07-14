"use client";

import type { Data } from "plotly.js";

import { PlotlyChart } from "@/components/charts/plotly-chart";
import type { MetricDeltaResponse } from "@/types/api";

export interface MetricComparisonChartProps {
  deltas: Record<string, MetricDeltaResponse>;
  height?: number;
}

/** A grouped bar chart comparing baseline vs. candidate values for every metric. */
export function MetricComparisonChart({ deltas, height = 300 }: MetricComparisonChartProps) {
  const entries = Object.values(deltas);
  const names = entries.map((entry) => entry.metric_name);

  const baseline: Data = {
    type: "bar",
    name: "Baseline",
    x: names,
    y: entries.map((entry) => entry.baseline_value),
    marker: { color: "#94a3b8" },
  };
  const candidate: Data = {
    type: "bar",
    name: "Candidate",
    x: names,
    y: entries.map((entry) => entry.candidate_value),
    marker: { color: "#7c5cff" },
  };

  return (
    <PlotlyChart
      data={[baseline, candidate]}
      layout={{ barmode: "group" }}
      height={height}
    />
  );
}
