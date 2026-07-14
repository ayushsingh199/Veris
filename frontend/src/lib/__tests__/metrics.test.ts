import { describe, expect, it } from "vitest";

import { average, metricValues, mostCommonTaskName, percentChange } from "@/lib/metrics";
import type { RunSummary } from "@/types/api";

function makeRun(overrides: Partial<RunSummary> = {}): RunSummary {
  return {
    run_id: "run-1",
    task_name: "email_classification",
    model: "gpt-4o-mini",
    provider: "mock",
    started_at: "2026-01-01T00:00:00Z",
    completed_at: "2026-01-01T00:00:01Z",
    total_records: 10,
    successful_predictions: 10,
    failed_predictions: 0,
    metric_values: {},
    labels: [],
    ...overrides,
  };
}

describe("average", () => {
  it("returns undefined for an empty list", () => {
    expect(average([])).toBeUndefined();
  });

  it("averages a list of numbers", () => {
    expect(average([1, 2, 3])).toBe(2);
  });
});

describe("metricValues", () => {
  it("extracts a named metric across runs, skipping runs missing it", () => {
    const runs = [
      makeRun({ metric_values: { accuracy: 0.9 } }),
      makeRun({ metric_values: {} }),
      makeRun({ metric_values: { accuracy: 0.8 } }),
    ];
    expect(metricValues(runs, "accuracy")).toEqual([0.9, 0.8]);
  });
});

describe("percentChange", () => {
  it("returns undefined with fewer than two data points", () => {
    expect(percentChange([makeRun({ metric_values: { accuracy: 0.9 } })], "accuracy")).toBeUndefined();
  });

  it("computes percent change between the first and second half, oldest first", () => {
    const runs = [
      makeRun({ run_id: "a", started_at: "2026-01-01T00:00:00Z", metric_values: { accuracy: 0.5 } }),
      makeRun({ run_id: "b", started_at: "2026-01-02T00:00:00Z", metric_values: { accuracy: 1.0 } }),
    ];
    expect(percentChange(runs, "accuracy")).toBe(100);
  });
});

describe("mostCommonTaskName", () => {
  it("returns the task name appearing most often", () => {
    const runs = [
      makeRun({ task_name: "a" }),
      makeRun({ task_name: "b" }),
      makeRun({ task_name: "a" }),
    ];
    expect(mostCommonTaskName(runs)).toBe("a");
  });

  it("returns undefined for an empty list", () => {
    expect(mostCommonTaskName([])).toBeUndefined();
  });
});
