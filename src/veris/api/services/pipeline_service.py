"""`PipelineService`: application-service wrapper over `EvaluationPipeline`.

A one-line composition — `veris.pipeline` already is the CI/CD
orchestration layer (Phase 10); this service exists only so routers never
import `veris.pipeline` directly, keeping the "routers call only services"
rule (Part B) uniform across every resource.
"""

from __future__ import annotations

import logging

from veris.pipeline.evaluation_pipeline import EvaluationPipeline
from veris.pipeline.models import PipelineContext, PipelineResult

_LOGGER = logging.getLogger(__name__)


class PipelineService:
    """Runs the full evaluate/compare/persist/report/notify pipeline for one request."""

    def __init__(self, pipeline: EvaluationPipeline) -> None:
        """Initialize the service.

        Args:
            pipeline: The composed evaluation pipeline to run.
        """
        self._pipeline = pipeline

    async def run(self, context: PipelineContext) -> PipelineResult:
        """Run the pipeline end-to-end for one context.

        Args:
            context: The task/branch/commit to evaluate.

        Returns:
            The completed `PipelineResult`.
        """
        _LOGGER.info(
            "Running CI/CD pipeline via API: task=%s branch=%s",
            context.task.task_name,
            context.branch,
        )
        return await self._pipeline.run(context)
