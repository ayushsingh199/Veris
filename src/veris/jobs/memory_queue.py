"""`InMemoryJobQueue`: the zero-config, single-process `JobQueue` backend.

Every mutation here runs to completion without an intervening `await`, so
on the single-threaded asyncio event loop every Veris process already
runs on, these plain dict operations cannot interleave with each other —
no additional lock is needed beyond `asyncio.Queue`'s own coroutine-safe
internals (used for `dequeue`).
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from veris.jobs.exceptions import JobNotFoundError
from veris.jobs.models import Job, JobStatus
from veris.jobs.queue import JobQueue

_LOGGER = logging.getLogger(__name__)


class InMemoryJobQueue(JobQueue):
    """An in-process `JobQueue`. Every job is lost when the process exits."""

    def __init__(self) -> None:
        """Initialize an empty queue."""
        self._jobs: dict[str, Job] = {}
        self._pending: asyncio.Queue[str] = asyncio.Queue()

    def enqueue(self, job_type: str, payload: dict[str, Any]) -> Job:
        """Schedule a new job for execution.

        Args:
            job_type: The registered handler name this job should run under.
            payload: Handler-specific input data.

        Returns:
            The newly created `Job`, in `PENDING` status.
        """
        job = Job(
            job_id=str(uuid.uuid4()),
            job_type=job_type,
            payload=payload,
            created_at=datetime.now(UTC),
        )
        self._jobs[job.job_id] = job
        self._pending.put_nowait(job.job_id)
        _LOGGER.info("Enqueued job: job_id=%s job_type=%s", job.job_id, job_type)
        return job

    async def dequeue(self) -> Job:
        """Wait for and return the next pending job.

        Returns:
            The next `Job` to execute, still in `PENDING` status.
        """
        job_id = await self._pending.get()
        return self._jobs[job_id]

    def get(self, job_id: str) -> Job | None:
        """Look up one job by id.

        Args:
            job_id: The job to look up.

        Returns:
            The `Job`, or None if no job with that id exists.
        """
        return self._jobs.get(job_id)

    def list_jobs(self, *, status: JobStatus | None = None) -> list[Job]:
        """List every known job, optionally filtered by status.

        Args:
            status: If given, only jobs currently in this status are returned.

        Returns:
            Matching jobs, in the order they were enqueued.
        """
        jobs = list(self._jobs.values())
        if status is not None:
            jobs = [job for job in jobs if job.status == status]
        return jobs

    def mark_running(self, job_id: str) -> None:
        """Transition a job to `RUNNING` and stamp `started_at`.

        Args:
            job_id: The job to update.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        job = self._require(job_id)
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(UTC)

    def mark_succeeded(self, job_id: str, result: Any) -> None:
        """Transition a job to `SUCCEEDED`, stamping its result and `completed_at`.

        Args:
            job_id: The job to update.
            result: The handler's return value.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        job = self._require(job_id)
        job.status = JobStatus.SUCCEEDED
        job.result = result
        job.completed_at = datetime.now(UTC)

    def mark_failed(self, job_id: str, error: str) -> None:
        """Transition a job to `FAILED`, stamping its error and `completed_at`.

        Args:
            job_id: The job to update.
            error: A description of the failure.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        job = self._require(job_id)
        job.status = JobStatus.FAILED
        job.error = error
        job.completed_at = datetime.now(UTC)

    def _require(self, job_id: str) -> Job:
        """Look up a job or raise if it doesn't exist.

        Args:
            job_id: The job to look up.

        Returns:
            The `Job`.

        Raises:
            JobNotFoundError: If no job with that id exists.
        """
        job = self._jobs.get(job_id)
        if job is None:
            raise JobNotFoundError(f"No job with id {job_id!r}")
        return job
