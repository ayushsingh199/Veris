"""Evaluation job handler: runs an `EvaluationTask` end-to-end via `EvaluationRunner`.

Pure composition — `EvaluationRunner` is the unchanged Phase 5 engine,
reused exactly as `veris.pipeline` and `veris.api.services` already reuse
it. Nothing about evaluation is reimplemented here.
"""

from __future__ import annotations

import logging
from typing import Any

from veris.evaluation.models import EvaluationTask
from veris.evaluation.runner import EvaluationRunner

_LOGGER = logging.getLogger(__name__)


async def run_evaluation_job(payload: dict[str, Any]) -> dict[str, Any]:
    """Run one evaluation task from a job payload.

    Args:
        payload: Must contain `task_name`, `model`, and `metrics` (a list
            of registered metric names). May contain `provider`,
            `prompt_version`, `dataset_version`, and `description`.

    Returns:
        A dict with the completed run's `run_id` and its metric values.

    Raises:
        KeyError: If a required payload field is missing.
        TaskNotRegisteredError: If `task_name` has no registered handler.
        PromptNotFoundError: If the requested (or any) prompt is unavailable.
        DatasetNotFoundError: If the task's dataset is unavailable.
        ProviderNotRegisteredError: If `provider` is not registered.
    """
    task = EvaluationTask(
        task_name=payload["task_name"],
        description=payload.get(
            "description", f"Job-triggered evaluation of {payload['task_name']}"
        ),
        prompt_version=payload.get("prompt_version"),
        dataset_version=payload.get("dataset_version"),
        provider=payload.get("provider", "mock"),
        model=payload["model"],
        metrics=payload["metrics"],
    )
    result = await EvaluationRunner().run(task)
    _LOGGER.info("Evaluation job completed: run_id=%s", result.run_id)
    return {
        "run_id": result.run_id,
        "metrics": {metric.metric_name: metric.value for metric in result.summary.metrics},
    }
