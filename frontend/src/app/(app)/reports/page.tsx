"use client";

import { FileBarChart } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { DataTable, type DataTableColumn } from "@/components/design-system/data-table";
import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Pagination } from "@/components/design-system/pagination";
import { SearchBox } from "@/components/design-system/search-box";
import { Skeleton } from "@/components/ui/skeleton";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { useRuns } from "@/hooks/use-runs";
import { formatDate } from "@/lib/format";
import type { RunSummary } from "@/types/api";

const LIMIT = 25;

export default function ReportsPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const debouncedSearch = useDebouncedValue(search);

  const runsQuery = useRuns({ limit: LIMIT, offset, task_name: debouncedSearch || undefined });
  const items = runsQuery.data?.items ?? [];

  const columns: DataTableColumn<RunSummary>[] = [
    { id: "task_name", header: "Task", cell: (run) => <span className="font-medium">{run.task_name}</span> },
    { id: "model", header: "Model", cell: (run) => run.model },
    { id: "run_id", header: "Run", cell: (run) => <span className="font-mono text-xs">{run.run_id.slice(0, 12)}</span> },
    { id: "completed_at", header: "Generated", cell: (run) => formatDate(run.completed_at) },
  ];

  if (runsQuery.error) {
    return <ErrorState error={runsQuery.error} onRetry={() => runsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports"
        description="Standalone HTML evaluation reports, generated per run — preview, download, or share."
      />

      <SearchBox
        value={search}
        onChange={setSearch}
        placeholder="Filter by exact task name…"
        className="sm:max-w-sm"
      />

      {runsQuery.isLoading ? (
        <Skeleton className="h-96 w-full rounded-xl" />
      ) : items.length === 0 ? (
        <EmptyState icon={FileBarChart} title="No reports yet" description="Run an evaluation to generate one." />
      ) : (
        <>
          <DataTable
            columns={columns}
            data={items}
            getRowId={(run) => run.run_id}
            onRowClick={(run) => router.push(`/reports/${run.run_id}`)}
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
