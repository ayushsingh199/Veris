"""`Worker`: continuously dequeues jobs from a `JobQueue` and executes them via a `JobRunner`."""

from __future__ import annotations

import asyncio
import logging

from veris.jobs.models import Job
from veris.jobs.queue import JobQueue
from veris.jobs.runner import JobRunner
from veris.observability.tracing import LoggingTracer, Tracer

_LOGGER = logging.getLogger(__name__)


class Worker:
    """Runs a dequeue-execute loop until asked to stop (Part B: graceful shutdown)."""

    def __init__(self, queue: JobQueue, runner: JobRunner, *, tracer: Tracer | None = None) -> None:
        """Initialize the worker.

        Args:
            queue: Where jobs are pulled from.
            runner: Executes each dequeued job against its registered handler.
            tracer: Times each job execution, correlated by job id. Defaults
                to a `LoggingTracer`.
        """
        self._queue = queue
        self._runner = runner
        self._tracer = tracer or LoggingTracer()
        self._stop_event = asyncio.Event()

    async def run_forever(self) -> None:
        """Dequeue and execute jobs until `stop()` is called.

        A job whose handler raises never crashes the loop: the failure is
        logged and the job is marked `FAILED`, and the worker moves on to
        the next job.
        """
        _LOGGER.info("Worker starting")
        while not self._stop_event.is_set():
            dequeue_task: asyncio.Task[Job] = asyncio.ensure_future(self._queue.dequeue())
            stop_task: asyncio.Task[bool] = asyncio.ensure_future(self._stop_event.wait())
            done, pending = await asyncio.wait(
                {dequeue_task, stop_task}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
            if stop_task in done:
                dequeue_task.cancel()
                break
            await self._execute_one(dequeue_task.result())
        _LOGGER.info("Worker stopped")

    def stop(self) -> None:
        """Signal `run_forever` to return once its current wait completes."""
        self._stop_event.set()

    async def _execute_one(self, job: Job) -> None:
        """Mark a job running, execute it, and record its outcome.

        Args:
            job: The dequeued `Job` to execute.
        """
        self._queue.mark_running(job.job_id)
        _LOGGER.info("Executing job: job_id=%s job_type=%s", job.job_id, job.job_type)
        try:
            with self._tracer.start_span(f"job.{job.job_type}", correlation_id=job.job_id):
                result = await self._runner.execute(job)
        except Exception as exc:
            _LOGGER.exception("Job failed: job_id=%s job_type=%s", job.job_id, job.job_type)
            self._queue.mark_failed(job.job_id, str(exc))
            return
        self._queue.mark_succeeded(job.job_id, result)
        _LOGGER.info("Job succeeded: job_id=%s job_type=%s", job.job_id, job.job_type)
