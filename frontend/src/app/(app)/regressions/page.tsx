"use client";

import { GitCompareArrows } from "lucide-react";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { DataTable, type DataTableColumn } from "@/components/design-system/data-table";
import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Pagination } from "@/components/design-system/pagination";
import { SearchBox } from "@/components/design-system/search-box";
import { SeverityBadge } from "@/components/design-system/status-badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { useRegressions } from "@/hooks/use-regressions";
import { formatDate } from "@/lib/format";
import type { RegressionSummary, Severity } from "@/types/api";

const LIMIT = 25;
const SEVERITY_FILTERS: (Severity | "all")[] = ["all", "CRITICAL", "WARNING", "PASS"];

export default function RegressionsPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState<(typeof SEVERITY_FILTERS)[number]>("all");
  const [offset, setOffset] = useState(0);
  const debouncedSearch = useDebouncedValue(search);

  const regressionsQuery = useRegressions({
    limit: LIMIT,
    offset,
    severity: severity === "all" ? undefined : severity,
  });
  const items = useMemo(() => regressionsQuery.data?.items ?? [], [regressionsQuery.data]);

  const filtered = useMemo(() => {
    const needle = debouncedSearch.trim().toLowerCase();
    if (!needle) return items;
    return items.filter(
      (regression) =>
        regression.task_name.toLowerCase().includes(needle) ||
        regression.baseline_run_id.toLowerCase().includes(needle) ||
        regression.candidate_run_id.toLowerCase().includes(needle),
    );
  }, [items, debouncedSearch]);

  const columns: DataTableColumn<RegressionSummary>[] = [
    {
      id: "severity",
      header: "Severity",
      cell: (regression) => <SeverityBadge severity={regression.overall_severity as Severity} />,
    },
    {
      id: "task_name",
      header: "Task",
      cell: (regression) => <span className="font-medium">{regression.task_name}</span>,
    },
    {
      id: "comparison",
      header: "Comparison",
      cell: (regression) => (
        <span className="font-mono text-xs text-muted-foreground">
          {regression.baseline_run_id.slice(0, 8)} → {regression.candidate_run_id.slice(0, 8)}
        </span>
      ),
    },
    {
      id: "rules",
      header: "Rules",
      cell: (regression) => `${regression.rules_passed} passed / ${regression.rules_failed} failed`,
    },
    {
      id: "score",
      header: "Regression score",
      cell: (regression) => `${(regression.overall_regression_score * 100).toFixed(1)}%`,
    },
    {
      id: "compared_at",
      header: "Compared",
      cell: (regression) => formatDate(regression.compared_at),
    },
  ];

  if (regressionsQuery.error) {
    return <ErrorState error={regressionsQuery.error} onRetry={() => regressionsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Regressions"
        description="Every baseline-vs-candidate comparison Veris has evaluated."
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <SearchBox
          value={search}
          onChange={setSearch}
          placeholder="Search by task or run id…"
          className="sm:max-w-sm"
        />
        <Select value={severity} onValueChange={(value) => setSeverity(value as typeof severity)}>
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Severity" />
          </SelectTrigger>
          <SelectContent>
            {SEVERITY_FILTERS.map((option) => (
              <SelectItem key={option} value={option}>
                {option === "all" ? "All severities" : option}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {regressionsQuery.isLoading ? (
        <Skeleton className="h-96 w-full rounded-xl" />
      ) : filtered.length === 0 ? (
        <EmptyState icon={GitCompareArrows} title="No regressions found" />
      ) : (
        <>
          <DataTable
            columns={columns}
            data={filtered}
            getRowId={(regression) => regression.comparison_id}
            onRowClick={(regression) => router.push(`/regressions/${regression.comparison_id}`)}
          />
          <Pagination
            offset={offset}
            limit={LIMIT}
            total={regressionsQuery.data?.total ?? 0}
            onOffsetChange={setOffset}
          />
        </>
      )}
    </div>
  );
}
