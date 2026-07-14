import type { RunSummary } from "@/types/api";

export function average(values: number[]): number | undefined {
  if (values.length === 0) return undefined;
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

export function metricValues(runs: RunSummary[], metricName: string): number[] {
  return runs
    .map((run) => run.metric_values[metricName])
    .filter((value): value is number => typeof value === "number");
}

/** Splits a metric's values in half by recency and returns the percent change (2nd half vs 1st). */
export function percentChange(runs: RunSummary[], metricName: string): number | undefined {
  const sorted = [...runs].sort(
    (a, b) => new Date(a.started_at).getTime() - new Date(b.started_at).getTime(),
  );
  const values = metricValues(sorted, metricName);
  if (values.length < 2) return undefined;
  const midpoint = Math.floor(values.length / 2);
  const firstHalf = average(values.slice(0, midpoint));
  const secondHalf = average(values.slice(midpoint));
  if (firstHalf === undefined || secondHalf === undefined || firstHalf === 0) return undefined;
  return ((secondHalf - firstHalf) / firstHalf) * 100;
}

export function mostCommonTaskName(runs: RunSummary[]): string | undefined {
  const counts = new Map<string, number>();
  for (const run of runs) {
    counts.set(run.task_name, (counts.get(run.task_name) ?? 0) + 1);
  }
  let best: string | undefined;
  let bestCount = 0;
  for (const [taskName, count] of counts) {
    if (count > bestCount) {
      best = taskName;
      bestCount = count;
    }
  }
  return best;
}
