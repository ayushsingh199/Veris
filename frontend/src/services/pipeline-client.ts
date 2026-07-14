import { apiFetch } from "@/services/api-client";
import type { PipelineRunRequest, PipelineRunResponse } from "@/types/api";

/** Typed client for `/api/v1/pipeline`. */
export const PipelineClient = {
  run: (request: PipelineRunRequest) =>
    apiFetch<PipelineRunResponse>("/api/v1/pipeline/run", { method: "POST", body: request }),
};
