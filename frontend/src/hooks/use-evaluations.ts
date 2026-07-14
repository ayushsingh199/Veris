import { useMutation, useQueryClient } from "@tanstack/react-query";

import { runKeys } from "@/hooks/use-runs";
import { EvaluationClient } from "@/services/evaluation-client";
import type { EvaluationRequest } from "@/types/api";

export function useCreateEvaluation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: EvaluationRequest) => EvaluationClient.create(request),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: runKeys.all });
    },
  });
}
