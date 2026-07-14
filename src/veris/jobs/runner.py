"""`JobRunner`: maps a job's `job_type` to a registered handler and executes it."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from veris.jobs.exceptions import JobHandlerNotRegisteredError
from veris.jobs.models import Job

_LOGGER = logging.getLogger(__name__)

JobHandler = Callable[[dict[str, Any]], Awaitable[Any]]
"""An async callable executing one job's payload and returning its result."""


class JobRunner:
    """Holds a registry of job handlers and executes a `Job` against the right one."""

    def __init__(self) -> None:
        """Initialize an empty handler registry."""
        self._handlers: dict[str, JobHandler] = {}

    def register(self, job_type: str, handler: JobHandler) -> None:
        """Register the handler that executes jobs of one type.

        Args:
            job_type: The job type this handler executes.
            handler: An async callable taking the job's payload and
                returning its result.
        """
        if job_type in self._handlers:
            _LOGGER.warning("Overwriting job handler: job_type=%s", job_type)
        self._handlers[job_type] = handler
        _LOGGER.info("Registered job handler: job_type=%s", job_type)

    async def execute(self, job: Job) -> Any:
        """Execute one job against its registered handler.

        Args:
            job: The job to execute.

        Returns:
            The handler's return value.

        Raises:
            JobHandlerNotRegisteredError: If `job.job_type` has no registered handler.
        """
        try:
            handler = self._handlers[job.job_type]
        except KeyError as exc:
            raise JobHandlerNotRegisteredError(
                f"No handler registered for job_type={job.job_type!r}"
            ) from exc
        return await handler(job.payload)

    def registered_job_types(self) -> list[str]:
        """List every registered job type.

        Returns:
            Registered job type names, sorted alphabetically.
        """
        return sorted(self._handlers)
