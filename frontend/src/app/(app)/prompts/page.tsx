"use client";

import { MessageSquareText } from "lucide-react";
import Link from "next/link";

import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { usePrompts } from "@/hooks/use-prompts";
import { formatDate } from "@/lib/format";

export default function PromptsPage() {
  const promptsQuery = usePrompts();

  if (promptsQuery.error) {
    return <ErrorState error={promptsQuery.error} onRetry={() => promptsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Prompts" description="Every versioned prompt Veris evaluates against." />

      {promptsQuery.isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-40 w-full rounded-xl" />
          ))}
        </div>
      )}

      {promptsQuery.data && promptsQuery.data.length === 0 && (
        <EmptyState icon={MessageSquareText} title="No prompt versions found" />
      )}

      {promptsQuery.data && promptsQuery.data.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {promptsQuery.data.map((prompt) => (
            <Link key={prompt.version} href={`/prompts/${prompt.version}`}>
              <Card className="h-full transition-colors hover:border-ring">
                <CardContent className="space-y-3 p-5">
                  <div className="flex items-center justify-between">
                    <Badge variant="secondary" className="font-mono">
                      {prompt.version}
                    </Badge>
                    <span className="text-xs text-muted-foreground">
                      {formatDate(prompt.created_at)}
                    </span>
                  </div>
                  <p className="line-clamp-2 text-sm font-medium">{prompt.description}</p>
                  <div className="flex flex-wrap gap-1.5 text-xs text-muted-foreground">
                    <span>{prompt.model_name}</span>
                    <span>·</span>
                    <span>temp {prompt.temperature}</span>
                    <span>·</span>
                    <span>{prompt.few_shot_example_count} examples</span>
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
