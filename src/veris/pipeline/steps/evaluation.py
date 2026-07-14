"""`EvaluationStep`: runs the evaluation task and derives lightweight run metadata.

Wraps `EvaluationRunner` — the pipeline never recomputes a prediction or a
metric. `RunMetadata` is derived here directly from the `EvaluationResult`
and its `ArtifactManifest`, the same field mapping
`veris.storage.mappers.run_row_to_metadata` uses for persisted runs, so a
pipeline run produces identically-shaped metadata whether or not
`PersistenceStep` later overwrites it with the authoritative, persisted copy.
"""

from __future__ import annotations

import logging

from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.results import ArtifactManifest, EvaluationResult
from veris.evaluation.runner import EvaluationRunner
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep
from veris.regression.models import RunMetadata

_LOGGER = logging.getLogger(__name__)


class EvaluationStep(PipelineStep):
    """Runs the pipeline's `EvaluationTask` end-to-end via `EvaluationRunner`."""

    name = "evaluation"
    required = True

    def __init__(
        self,
        *,
        runner: EvaluationRunner | None = None,
        artifact_repository: ArtifactRepository | None = None,
    ) -> None:
        """Initialize the step.

        Args:
            runner: Executes the evaluation task. Defaults to a new
                `EvaluationRunner` built from `artifact_repository`.
            artifact_repository: Where run artifacts are stored, used both
                to build the default `runner` and to read back the run's
                `ArtifactManifest` afterward. If `runner` is given with a
                *different* repository, it must still resolve to the same
                underlying storage this step reads from.
        """
        self._artifact_repository = artifact_repository or FileSystemArtifactRepository()
        self._runner = runner or EvaluationRunner(artifact_repository=self._artifact_repository)

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Run the task, then derive its `RunMetadata` and `ArtifactManifest`.

        Args:
            context: The pipeline state so far.

        Returns:
            `context` with `evaluation_result`, `artifact_manifest`, and an
            initial `run_metadata` all set.

        Raises:
            TaskNotRegisteredError: If the task name has no registered handler.
            PromptNotFoundError: If the requested (or any) prompt is unavailable.
            DatasetNotFoundError: If the task's dataset is unavailable.
            ProviderNotRegisteredError: If the task's provider is not registered.
        """
        result = await self._runner.run(context.task)
        manifest = self._artifact_repository.load_manifest(result.run_id)

        context.evaluation_result = result
        context.artifact_manifest = manifest
        context.run_metadata = _derive_run_metadata(result, manifest)
        _LOGGER.info("Evaluation complete: run_id=%s", result.run_id)
        return context


def _derive_run_metadata(result: EvaluationResult, manifest: ArtifactManifest) -> RunMetadata:
    """Derive lightweight `RunMetadata` directly from an in-memory evaluation result.

    Args:
        result: The completed evaluation result.
        manifest: The manifest describing where its artifacts were written.

    Returns:
        A `RunMetadata` with no storage bookkeeping fields set (no
        `schema_version`, `labels`, `created_at`) — those only exist once
        `PersistenceStep` has actually persisted the run.
    """
    summary = result.summary
    return RunMetadata(
        run_id=result.run_id,
        task_name=summary.task_name,
        model=result.task.model,
        provider=result.task.provider,
        prompt_version=result.task.prompt_version,
        dataset_version=result.task.dataset_version,
        started_at=summary.started_at,
        completed_at=summary.completed_at,
        total_records=summary.total_records,
        successful_predictions=summary.successful_predictions,
        failed_predictions=summary.failed_predictions,
        metric_values={metric.metric_name: metric.value for metric in summary.metrics},
        artifact_dir=manifest.artifact_dir,
    )
