"""`JobQueue`: the port every backend implements.

`InMemoryJobQueue` is the only implementation today, but nothing in this
port assumes an in-process backend — a future Celery/RQ/Dramatiq-backed
`JobQueue` would satisfy the exact same interface, so `JobRunner` and
`Worker` would need no changes to run against it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from veris.jobs.models import Job, JobStatus


class JobQueue(ABC):
    """Schedules jobs and tracks their lifecycle state."""

    @abstractmethod
    def enqueue(self, job_type: str, payload: dict[str, Any]) -> Job:
        """Schedule a new job for execution.

        Args:
            job_type: The registered handler name this job should run under.
            payload: Handler-specific input data.

        Returns:
            The newly created `Job`, in `PENDING` status.
        """
        raise NotImplementedError

    @abstractmethod
    async def dequeue(self) -> Job:
        """Wait for and return the next pending job.

        Returns:
            The next `Job` to execute, still in `PENDING` status — the
            caller (a `Worker`) is responsible for calling `mark_running`.
        """
        raise NotImplementedError

    @abstractmethod
    def get(self, job_id: str) -> Job | None:
        """Look up one job by id.

        Args:
            job_id: The job to look up.

        Returns:
            The `Job`, or None if no job with that id exists.
        """
        raise NotImplementedError

    @abstractmethod
    def list_jobs(self, *, status: JobStatus | None = None) -> list[Job]:
        """List every known job, optionally filtered by status.

        Args:
            status: If given, only jobs currently in this status are returned.

        Returns:
            Matching jobs, in the order they were enqueued.
        """
        raise NotImplementedError

    @abstractmethod
    def mark_running(self, job_id: str) -> None:
        """Transition a job to `RUNNING` and stamp `started_at`.

        Args:
            job_id: The job to update.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        raise NotImplementedError

    @abstractmethod
    def mark_succeeded(self, job_id: str, result: Any) -> None:
        """Transition a job to `SUCCEEDED`, stamping its result and `completed_at`.

        Args:
            job_id: The job to update.
            result: The handler's return value.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        raise NotImplementedError

    @abstractmethod
    def mark_failed(self, job_id: str, error: str) -> None:
        """Transition a job to `FAILED`, stamping its error and `completed_at`.

        Args:
            job_id: The job to update.
            error: A description of the failure.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        raise NotImplementedError
