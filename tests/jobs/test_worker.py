"""Tests for `Worker`."""

from __future__ import annotations

import asyncio
from typing import Any

from veris.jobs.memory_queue import InMemoryJobQueue
from veris.jobs.models import JobStatus
from veris.jobs.runner import JobRunner
from veris.jobs.worker import Worker

_TIMEOUT_SECONDS = 2.0


async def test_worker_executes_an_enqueued_job_and_records_its_result() -> None:
    """A successful handler's return value is recorded and the job marked SUCCEEDED."""
    queue = InMemoryJobQueue()
    runner = JobRunner()

    async def handler(payload: dict[str, Any]) -> dict[str, Any]:
        return {"doubled": payload["value"] * 2}

    runner.register("double", handler)
    worker = Worker(queue, runner)
    job = queue.enqueue("double", {"value": 21})

    worker_task = asyncio.ensure_future(worker.run_forever())
    await asyncio.wait_for(
        _wait_for_status(queue, job.job_id, JobStatus.SUCCEEDED), _TIMEOUT_SECONDS
    )
    worker.stop()
    await asyncio.wait_for(worker_task, _TIMEOUT_SECONDS)

    completed = queue.get(job.job_id)
    assert completed is not None
    assert completed.result == {"doubled": 42}


async def test_worker_marks_a_failing_job_failed_without_crashing_the_loop() -> None:
    """A handler that raises marks its job FAILED, and the worker keeps processing."""
    queue = InMemoryJobQueue()
    runner = JobRunner()

    async def failing_handler(payload: dict[str, Any]) -> None:
        raise RuntimeError("boom")

    async def ok_handler(payload: dict[str, Any]) -> str:
        return "fine"

    runner.register("fail", failing_handler)
    runner.register("ok", ok_handler)
    worker = Worker(queue, runner)

    failing_job = queue.enqueue("fail", {})
    ok_job = queue.enqueue("ok", {})

    worker_task = asyncio.ensure_future(worker.run_forever())
    await asyncio.wait_for(
        _wait_for_status(queue, ok_job.job_id, JobStatus.SUCCEEDED), _TIMEOUT_SECONDS
    )
    worker.stop()
    await asyncio.wait_for(worker_task, _TIMEOUT_SECONDS)

    failed = queue.get(failing_job.job_id)
    assert failed is not None
    assert failed.status == JobStatus.FAILED
    assert failed.error is not None and "boom" in failed.error


async def test_worker_stop_before_any_job_returns_cleanly() -> None:
    """Calling stop() before any job is enqueued returns run_forever() promptly."""
    worker = Worker(InMemoryJobQueue(), JobRunner())
    worker.stop()
    await asyncio.wait_for(worker.run_forever(), _TIMEOUT_SECONDS)


async def _wait_for_status(queue: InMemoryJobQueue, job_id: str, status: JobStatus) -> None:
    """Poll until a job reaches the given status."""
    while True:
        job = queue.get(job_id)
        if job is not None and job.status == status:
            return
        await asyncio.sleep(0.01)
