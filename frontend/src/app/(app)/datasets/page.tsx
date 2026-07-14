"use client";

import { Database } from "lucide-react";
import { useMemo, useState } from "react";

import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { SearchBox } from "@/components/design-system/search-box";
import { VirtualizedList } from "@/components/design-system/virtualized-list";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { useDatasetRecords, useDatasetStatistics } from "@/hooks/use-datasets";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { formatPercent } from "@/lib/format";

const DIFFICULTIES = ["all", "easy", "medium", "hard"] as const;

export default function DatasetsPage() {
  const [search, setSearch] = useState("");
  const [difficulty, setDifficulty] = useState<(typeof DIFFICULTIES)[number]>("all");
  const debouncedSearch = useDebouncedValue(search);

  const recordsQuery = useDatasetRecords({
    search: debouncedSearch || undefined,
    difficulty: difficulty === "all" ? undefined : difficulty,
    limit: 500,
  });
  const statsQuery = useDatasetStatistics();

  const records = useMemo(() => recordsQuery.data?.items ?? [], [recordsQuery.data]);

  if (recordsQuery.error) {
    return <ErrorState error={recordsQuery.error} onRetry={() => recordsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Golden Dataset"
        description="The hand-curated ground-truth records every evaluation is scored against."
      />

      <div className="grid gap-4 lg:grid-cols-4">
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-base">Health</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {statsQuery.isLoading && <Skeleton className="h-20 w-full" />}
            {statsQuery.data && (
              <>
                <div>
                  <div className="mb-1 flex justify-between text-xs text-muted-foreground">
                    <span>Health score</span>
                    <span>{formatPercent(statsQuery.data.health_score)}</span>
                  </div>
                  <Progress value={statsQuery.data.health_score * 100} />
                </div>
                <p className="text-sm text-muted-foreground">
                  {statsQuery.data.total_records} records ·{" "}
                  {statsQuery.data.duplicate_ids.length} duplicate id(s)
                </p>
              </>
            )}
          </CardContent>
        </Card>
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-base">Difficulty</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-1.5">
            {statsQuery.data &&
              Object.entries(statsQuery.data.difficulty_distribution).map(([key, count]) => (
                <Badge key={key} variant="outline">
                  {key}: {count}
                </Badge>
              ))}
          </CardContent>
        </Card>
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Top tags</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-1.5">
            {statsQuery.data &&
              Object.entries(statsQuery.data.tag_distribution)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 10)
                .map(([tag, count]) => (
                  <Badge key={tag} variant="secondary">
                    {tag} ({count})
                  </Badge>
                ))}
          </CardContent>
        </Card>
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <SearchBox
          value={search}
          onChange={setSearch}
          placeholder="Search email text, summary, or id…"
          className="sm:max-w-sm"
        />
        <Select value={difficulty} onValueChange={(value) => setDifficulty(value as typeof difficulty)}>
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Difficulty" />
          </SelectTrigger>
          <SelectContent>
            {DIFFICULTIES.map((option) => (
              <SelectItem key={option} value={option}>
                {option === "all" ? "All difficulties" : option}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {recordsQuery.isLoading ? (
        <Skeleton className="h-96 w-full rounded-xl" />
      ) : records.length === 0 ? (
        <EmptyState icon={Database} title="No records found" />
      ) : (
        <div className="rounded-xl border border-border">
          <VirtualizedList
            items={records}
            estimateSize={92}
            getItemKey={(record) => record.id}
            height={560}
            renderItem={(record) => (
              <div className="border-b border-border p-4">
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-muted-foreground">{record.id}</span>
                  <div className="flex gap-1.5">
                    <Badge variant="outline">{record.difficulty}</Badge>
                    <Badge variant="secondary">{record.expected_category}</Badge>
                  </div>
                </div>
                <p className="line-clamp-2 text-sm">{record.email}</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Expected: {record.expected_summary}
                </p>
                {record.tags.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {record.tags.map((tag) => (
                      <Badge key={tag} variant="outline" className="text-[10px]">
                        {tag}
                      </Badge>
                    ))}
                  </div>
                )}
              </div>
            )}
          />
        </div>
      )}
    </div>
  );
}
