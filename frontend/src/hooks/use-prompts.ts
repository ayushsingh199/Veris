import { useQuery } from "@tanstack/react-query";

import { PromptClient } from "@/services/prompt-client";

export const promptKeys = {
  all: ["prompts"] as const,
  detail: (version: string) => ["prompts", "detail", version] as const,
};

export function usePrompts() {
  return useQuery({
    queryKey: promptKeys.all,
    queryFn: PromptClient.list,
  });
}

export function usePrompt(version: string | undefined) {
  return useQuery({
    queryKey: promptKeys.detail(version ?? ""),
    queryFn: () => PromptClient.get(version as string),
    enabled: Boolean(version),
  });
}
