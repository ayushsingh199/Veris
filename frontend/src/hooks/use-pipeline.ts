import { useMutation, useQueryClient } from "@tanstack/react-query";

import { runKeys } from "@/hooks/use-runs";
import { PipelineClient } from "@/services/pipeline-client";
import type { PipelineRunRequest } from "@/types/api";

export function useRunPipeline() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: PipelineRunRequest) => PipelineClient.run(request),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: runKeys.all });
    },
  });
}
