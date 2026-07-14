import { apiFetch } from "@/services/api-client";
import type { EvaluationRequest, EvaluationResponse } from "@/types/api";

/** Typed client for `/api/v1/evaluations`. */
export const EvaluationClient = {
  create: (request: EvaluationRequest) =>
    apiFetch<EvaluationResponse>("/api/v1/evaluations", { method: "POST", body: request }),
  get: (runId: string) =>
    apiFetch<EvaluationResponse>(`/api/v1/evaluations/${encodeURIComponent(runId)}`),
};
