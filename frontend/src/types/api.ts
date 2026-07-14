/**
 * TypeScript mirrors of every `veris.api.schemas` Pydantic model.
 *
 * These are the REST contract types, not domain models — field names and
 * shapes match the JSON the API actually returns byte-for-byte, so a
 * router-side schema change is the only thing that should ever require
 * touching this file.
 */

export interface ErrorResponse {
  error_code: string;
  message: string;
  details: Record<string, unknown>;
  request_id: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthResponse {
  status: "ok";
}

export interface ReadinessCheck {
  name: string;
  healthy: boolean;
  detail: string | null;
}

export interface ReadyResponse {
  status: "ready" | "not_ready";
  checks: ReadinessCheck[];
}

export interface VersionResponse {
  version: string;
  api_version: string;
  environment: string;
  git_sha: string | null;
  build_timestamp: string | null;
  schema_version: number;
  migration_version: number;
}

export interface ConfigResponse {
  environment: string;
  log_level: string;
  log_format: string;
  llm_provider: string;
  storage_backend_configured: boolean;
  notifications_enabled_channels: string[];
  notifications_slack_configured: boolean;
  notifications_webhook_configured: boolean;
  auth_mode: "none" | "api_key";
}

export interface RunSummary {
  run_id: string;
  task_name: string;
  model: string;
  provider: string;
  started_at: string;
  completed_at: string;
  total_records: number;
  successful_predictions: number;
  failed_predictions: number;
  metric_values: Record<string, number>;
  labels: string[];
}

export interface RunDetail extends RunSummary {
  artifact_dir: string;
  prompt_version: string | null;
  dataset_version: string | null;
  schema_version: number | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface RunDeleteResponse {
  run_id: string;
  deleted: boolean;
}

export interface PredictionRecordResponse {
  record_id: string;
  input: Record<string, unknown>;
  expected_output: Record<string, unknown>;
  actual_output: Record<string, unknown> | null;
  error: string | null;
  latency_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  estimated_cost: number | null;
  timestamp: string;
}

export interface MetricResultResponse {
  metric_name: string;
  value: number;
  details: Record<string, unknown>;
}

export interface EvaluationRequest {
  task_name: string;
  model: string;
  provider?: string;
  prompt_version?: string | null;
  dataset_version?: string | null;
  metrics: string[];
  configuration?: Record<string, unknown>;
}

export interface EvaluationResponse {
  run_id: string;
  task_name: string;
  total_records: number;
  successful_predictions: number;
  failed_predictions: number;
  metrics: MetricResultResponse[];
  started_at: string;
  completed_at: string;
  duration_seconds: number;
}

export interface MetricDeltaResponse {
  metric_name: string;
  baseline_value: number;
  candidate_value: number;
  delta: number;
  percent_change: number | null;
}

export interface RegressionSummary {
  comparison_id: string;
  baseline_run_id: string;
  candidate_run_id: string;
  task_name: string;
  overall_severity: string;
  rules_passed: number;
  rules_failed: number;
  overall_regression_score: number;
  compared_at: string;
}

export interface RegressionDetail extends RegressionSummary {
  metric_deltas: Record<string, MetricDeltaResponse>;
  new_failures: string[];
  resolved_failures: string[];
}

export interface ReportResponse {
  run_id: string;
  generated_at: string;
  included_sections: string[];
  chart_count: number;
  download_url: string;
}

export interface NotificationTestRequest {
  title?: string;
  body?: string;
  severity?: string;
}

export interface NotificationTestResponse {
  queued: boolean;
  dedup_key: string;
  severity: string;
}

export interface PipelineRunRequest {
  task_name: string;
  model: string;
  provider?: string;
  prompt_version?: string | null;
  dataset_version?: string | null;
  metrics: string[];
  branch: string;
  commit_sha: string;
  pr_number?: number | null;
}

export interface PipelineRunResponse {
  queued: boolean;
  branch: string;
  commit_sha: string;
  task_name: string;
  message: string;
}

export interface FewShotExampleResponse {
  input: string;
  output: string;
}

export interface PromptSummary {
  version: string;
  description: string;
  model_name: string;
  temperature: number;
  max_tokens: number;
  created_at: string;
  few_shot_example_count: number;
}

export interface PromptDetail extends PromptSummary {
  system_prompt: string;
  few_shot_examples: FewShotExampleResponse[];
}

export interface DatasetRecordResponse {
  id: string;
  email: string;
  expected_category: string;
  expected_summary: string;
  difficulty: "easy" | "medium" | "hard";
  notes: string;
  tags: string[];
  created_at: string;
  dataset_version: string;
}

export interface DatasetStatisticsResponse {
  total_records: number;
  category_distribution: Record<string, number>;
  difficulty_distribution: Record<string, number>;
  tag_distribution: Record<string, number>;
  duplicate_ids: string[];
  records_missing_notes: number;
  health_score: number;
}

/** Severity levels the regression engine assigns, ordered least to most severe. */
export type Severity = "PASS" | "WARNING" | "CRITICAL";
