"""Background job system: `Job`, `JobStatus`, `JobQueue`, `JobRunner`, `Worker`.

`InMemoryJobQueue` is the zero-config default backend; the `JobQueue` port
is intentionally backend-agnostic — a future Celery/RQ/Dramatiq-backed
queue could be swapped in without changing `JobRunner`, `Worker`, or any
registered handler, mirroring how `RunStore` (Phase 7) and
`NotificationChannel` (Phase 9) keep their own backends swappable.
"""

from __future__ import annotations

import logging

from veris.jobs.exceptions import JobError, JobHandlerNotRegisteredError, JobNotFoundError
from veris.jobs.handlers import register_default_handlers
from veris.jobs.memory_queue import InMemoryJobQueue
from veris.jobs.models import Job, JobStatus
from veris.jobs.queue import JobQueue
from veris.jobs.runner import JobRunner
from veris.jobs.worker import Worker

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "InMemoryJobQueue",
    "Job",
    "JobError",
    "JobHandlerNotRegisteredError",
    "JobNotFoundError",
    "JobQueue",
    "JobRunner",
    "JobStatus",
    "Worker",
    "create_default_job_queue",
    "create_default_job_runner",
]


def create_default_job_queue() -> JobQueue:
    """Compose a ready-to-use `JobQueue`.

    Returns:
        An `InMemoryJobQueue` — Veris's zero-config default backend.
    """
    _LOGGER.debug("Created default job queue: backend=memory")
    return InMemoryJobQueue()


def create_default_job_runner() -> JobRunner:
    """Compose a `JobRunner` with every built-in job handler registered.

    Returns:
        A `JobRunner` ready to execute `'evaluation'`, `'reporting'`,
        `'notification'`, and `'drift'` jobs.
    """
    runner = JobRunner()
    register_default_handlers(runner)
    _LOGGER.info("Created default job runner: job_types=%s", runner.registered_job_types())
    return runner
