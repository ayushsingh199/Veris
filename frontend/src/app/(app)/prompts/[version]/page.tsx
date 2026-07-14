"use client";

import { useParams } from "next/navigation";
import { useMemo } from "react";

import { TextDiff } from "@/components/diff/text-diff";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { usePrompt, usePrompts } from "@/hooks/use-prompts";
import { formatDate } from "@/lib/format";

export default function PromptDetailPage() {
  const params = useParams<{ version: string }>();
  const promptQuery = usePrompt(params.version);
  const promptsQuery = usePrompts();

  const previousVersion = useMemo(() => {
    if (!promptsQuery.data) return undefined;
    const sorted = [...promptsQuery.data].sort(
      (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime(),
    );
    const index = sorted.findIndex((prompt) => prompt.version === params.version);
    return index >= 0 && index + 1 < sorted.length ? sorted[index + 1].version : undefined;
  }, [promptsQuery.data, params.version]);

  const previousPromptQuery = usePrompt(previousVersion);

  if (promptQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (promptQuery.error) {
    return <ErrorState error={promptQuery.error} onRetry={() => promptQuery.refetch()} />;
  }

  const prompt = promptQuery.data;
  if (!prompt) return null;

  const previous = previousPromptQuery.data;

  return (
    <div className="space-y-6">
      <PageHeader
        crumbs={[{ label: "Prompts", href: "/prompts" }]}
        title={`Prompt ${prompt.version}`}
        description={prompt.description}
        actions={<Badge variant="secondary">{prompt.model_name}</Badge>}
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Temperature</p>
            <p className="text-lg font-semibold">{prompt.temperature}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Max tokens</p>
            <p className="text-lg font-semibold">{prompt.max_tokens}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Created</p>
            <p className="text-lg font-semibold">{formatDate(prompt.created_at)}</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            System prompt{previous ? ` — diff vs. ${previous.version}` : ""}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <pre className="overflow-x-auto rounded-md bg-muted p-3 text-sm">
            {previous ? (
              <TextDiff oldText={previous.system_prompt} newText={prompt.system_prompt} side="new" />
            ) : (
              prompt.system_prompt
            )}
          </pre>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Few-shot examples ({prompt.few_shot_examples.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {prompt.few_shot_examples.length === 0 && (
            <p className="text-sm text-muted-foreground">No few-shot examples bundled.</p>
          )}
          {prompt.few_shot_examples.map((example, index) => (
            <div key={index} className="rounded-lg border border-border p-3 text-sm">
              <p className="mb-1 font-medium text-muted-foreground">Input</p>
              <p className="mb-2 whitespace-pre-wrap">{example.input}</p>
              <p className="mb-1 font-medium text-muted-foreground">Output</p>
              <p className="whitespace-pre-wrap">{example.output}</p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
