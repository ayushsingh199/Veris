"use client";

import { Gauge } from "lucide-react";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { DataTable, type DataTableColumn } from "@/components/design-system/data-table";
import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Pagination } from "@/components/design-system/pagination";
import { RunStatusBadge, type RunStatus } from "@/components/design-system/status-badge";
import { SearchBox } from "@/components/design-system/search-box";
import { Skeleton } from "@/components/ui/skeleton";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { useRuns } from "@/hooks/use-runs";
import { formatDate, formatDuration } from "@/lib/format";
import type { RunSummary } from "@/types/api";

const LIMIT = 25;

function runStatus(run: RunSummary): RunStatus {
  return run.failed_predictions > 0 ? "failed" : "succeeded";
}

export default function RunsPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [sortDescending, setSortDescending] = useState(true);
  const debouncedSearch = useDebouncedValue(search);

  const runsQuery = useRuns({ limit: LIMIT, offset });
  const items = useMemo(() => runsQuery.data?.items ?? [], [runsQuery.data]);

  const filtered = useMemo(() => {
    const needle = debouncedSearch.trim().toLowerCase();
    const matched = needle
      ? items.filter(
          (run) =>
            run.task_name.toLowerCase().includes(needle) ||
            run.model.toLowerCase().includes(needle) ||
            run.run_id.toLowerCase().includes(needle),
        )
      : items;
    return [...matched].sort((a, b) => {
      const diff = new Date(a.started_at).getTime() - new Date(b.started_at).getTime();
      return sortDescending ? -diff : diff;
    });
  }, [items, debouncedSearch, sortDescending]);

  const columns: DataTableColumn<RunSummary>[] = [
    {
      id: "status",
      header: "Status",
      cell: (run) => <RunStatusBadge status={runStatus(run)} />,
    },
    {
      id: "task_name",
      header: "Task",
      cell: (run) => <span className="font-medium">{run.task_name}</span>,
    },
    { id: "model", header: "Model", cell: (run) => run.model },
    { id: "provider", header: "Provider", cell: (run) => run.provider },
    {
      id: "accuracy",
      header: "Accuracy",
      cell: (run) =>
        typeof run.metric_values.accuracy === "number"
          ? `${(run.metric_values.accuracy * 100).toFixed(1)}%`
          : "—",
    },
    {
      id: "duration",
      header: "Duration",
      cell: (run) =>
        formatDuration(
          (new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000,
        ),
    },
    {
      id: "started_at",
      header: "Started",
      sortable: true,
      cell: (run) => formatDate(run.started_at),
    },
  ];

  if (runsQuery.error) {
    return <ErrorState error={runsQuery.error} onRetry={() => runsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Runs"
        description="Every evaluation run, GitHub Actions-style: filter, search, and drill into any run's full history."
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <SearchBox
          value={search}
          onChange={setSearch}
          placeholder="Search by task, model, or run id…"
          className="sm:max-w-sm"
        />
      </div>

      {runsQuery.isLoading ? (
        <Skeleton className="h-96 w-full rounded-xl" />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={Gauge}
          title="No runs found"
          description={search ? "Try a different search term." : "No evaluations have run yet."}
        />
      ) : (
        <>
          <DataTable
            columns={columns}
            data={filtered}
            getRowId={(run) => run.run_id}
            onRowClick={(run) => router.push(`/runs/${run.run_id}`)}
            sortKey="started_at"
            sortDirection={sortDescending ? "desc" : "asc"}
            onSortChange={() => setSortDescending((value) => !value)}
          />
          <Pagination
            offset={offset}
            limit={LIMIT}
            total={runsQuery.data?.total ?? 0}
            onOffsetChange={setOffset}
          />
        </>
      )}
    </div>
  );
}
