"use client";

import dynamic from "next/dynamic";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import type { Config, Data, Layout } from "plotly.js";

import { Skeleton } from "@/components/ui/skeleton";

// Plotly touches `window`/`document` at import time, so it can never be
// part of the server-rendered bundle — this is the one sanctioned place
// in the app a component is loaded client-only.
const Plot = dynamic(() => import("react-plotly.js"), {
  ssr: false,
  loading: () => <Skeleton className="h-full w-full" />,
});

export interface PlotlyChartProps {
  data: Data[];
  layout?: Partial<Layout>;
  config?: Partial<Config>;
  className?: string;
  height?: number;
}

const DEFAULT_CONFIG: Partial<Config> = {
  displaylogo: false,
  responsive: true,
  modeBarButtonsToRemove: ["lasso2d", "select2d"],
};

/**
 * The one place `react-plotly.js` is wired up — every chart in the app
 * (dashboard trends, regression metric deltas) renders through this
 * wrapper so theme-awareness and Plotly config stay consistent.
 */
export function PlotlyChart({ data, layout, config, className, height = 320 }: PlotlyChartProps) {
  const { resolvedTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  const isDark = mounted && resolvedTheme === "dark";
  const gridColor = isDark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.06)";
  const fontColor = isDark ? "rgba(255,255,255,0.75)" : "rgba(0,0,0,0.65)";

  const themedLayout: Partial<Layout> = {
    autosize: true,
    height,
    margin: { l: 48, r: 16, t: 16, b: 36 },
    paper_bgcolor: "transparent",
    plot_bgcolor: "transparent",
    font: { family: "var(--font-sans)", size: 12, color: fontColor },
    xaxis: { gridcolor: gridColor, zeroline: false, ...layout?.xaxis },
    yaxis: { gridcolor: gridColor, zeroline: false, ...layout?.yaxis },
    legend: { orientation: "h", y: -0.2 },
    ...layout,
  };

  return (
    <div className={className} style={{ width: "100%", height }}>
      <Plot
        data={data}
        layout={themedLayout}
        config={{ ...DEFAULT_CONFIG, ...config }}
        style={{ width: "100%", height: "100%" }}
        useResizeHandler
      />
    </div>
  );
}
