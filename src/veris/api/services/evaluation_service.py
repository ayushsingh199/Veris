"""`EvaluationService`: application-service wrapper over `EvaluationRunner`.

Runs synchronously (the caller needs the resulting `run_id` back in the
response, and `EvaluationRunner` generates it internally — there is no way
to hand that id to a caller before the run completes). Persistence is the
caller's job to background (Part J): this service never blocks its own
return on a `RunStore` write.
"""

from __future__ import annotations

import logging

from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.evaluation.models import EvaluationTask
from veris.evaluation.results import EvaluationResult
from veris.evaluation.runner import EvaluationRunner
from veris.storage.run_store import RunStore

_LOGGER = logging.getLogger(__name__)


class EvaluationService:
    """Runs an `EvaluationTask` and retrieves previously run evaluations."""

    def __init__(self, runner: EvaluationRunner, run_store: RunStore | None) -> None:
        """Initialize the service.

        Args:
            runner: Executes evaluation tasks.
            run_store: Where completed evaluations can later be retrieved
                from by run id. If None, `get_evaluation` always fails
                with `RunNotFoundInStoreError`.
        """
        self._runner = runner
        self._run_store = run_store

    async def run_evaluation(self, task: EvaluationTask) -> EvaluationResult:
        """Run an evaluation task end-to-end.

        Args:
            task: The evaluation to run.

        Returns:
            The full `EvaluationResult`.

        Raises:
            TaskNotRegisteredError: If `task.task_name` has no registered handler.
            ProviderNotRegisteredError: If `task.provider` is not registered.
        """
        _LOGGER.info("Running evaluation via API: task=%s model=%s", task.task_name, task.model)
        return await self._runner.run(task)

    def persist(self, result: EvaluationResult) -> None:
        """Persist a completed evaluation, if a `RunStore` is configured.

        Args:
            result: The evaluation result to persist.

        Notes:
            Intended to run as a FastAPI background task (Part J) after
            the response carrying `result` has already been sent — a
            silently skipped persistence (no store configured) is not an
            error here, unlike `RunService`, since evaluation itself
            already succeeded.
        """
        if self._run_store is None:
            _LOGGER.debug("No RunStore configured; skipping evaluation persistence")
            return
        self._run_store.save_run(result)
        _LOGGER.info("Persisted evaluation via API: run_id=%s", result.run_id)

    def get_evaluation(self, run_id: str) -> EvaluationResult:
        """Retrieve a previously run evaluation.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The persisted `EvaluationResult`.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        if self._run_store is None:
            raise ServiceUnavailableAPIError(
                "Persistent storage is not configured for this deployment."
            )
        return self._run_store.get_run(run_id)
