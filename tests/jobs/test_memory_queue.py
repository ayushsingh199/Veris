"""Tests for `InMemoryJobQueue`."""

from __future__ import annotations

import pytest

from veris.jobs.exceptions import JobNotFoundError
from veris.jobs.memory_queue import InMemoryJobQueue
from veris.jobs.models import JobStatus


def test_enqueue_returns_a_pending_job() -> None:
    """A newly enqueued job starts PENDING with the given type and payload."""
    queue = InMemoryJobQueue()
    job = queue.enqueue("evaluation", {"task_name": "t"})
    assert job.status == JobStatus.PENDING
    assert job.job_type == "evaluation"
    assert job.payload == {"task_name": "t"}


async def test_dequeue_returns_jobs_in_fifo_order() -> None:
    """dequeue() returns jobs in the order they were enqueued."""
    queue = InMemoryJobQueue()
    first = queue.enqueue("a", {})
    second = queue.enqueue("b", {})

    assert (await queue.dequeue()).job_id == first.job_id
    assert (await queue.dequeue()).job_id == second.job_id


def test_get_returns_none_for_an_unknown_job_id() -> None:
    """A lookup for a job_id that was never enqueued returns None."""
    assert InMemoryJobQueue().get("nonexistent") is None


def test_get_returns_the_enqueued_job() -> None:
    """get() returns the same job enqueue() returned."""
    queue = InMemoryJobQueue()
    job = queue.enqueue("evaluation", {})
    assert queue.get(job.job_id) is job


def test_list_jobs_returns_every_job_by_default() -> None:
    """list_jobs() with no filter returns every known job."""
    queue = InMemoryJobQueue()
    queue.enqueue("a", {})
    queue.enqueue("b", {})
    assert len(queue.list_jobs()) == 2


def test_list_jobs_filters_by_status() -> None:
    """list_jobs(status=...) returns only jobs currently in that status."""
    queue = InMemoryJobQueue()
    job = queue.enqueue("a", {})
    queue.enqueue("b", {})
    queue.mark_running(job.job_id)

    assert [j.job_id for j in queue.list_jobs(status=JobStatus.RUNNING)] == [job.job_id]
    assert len(queue.list_jobs(status=JobStatus.PENDING)) == 1


def test_mark_running_sets_status_and_started_at() -> None:
    """mark_running transitions to RUNNING and stamps started_at."""
    queue = InMemoryJobQueue()
    job = queue.enqueue("a", {})
    queue.mark_running(job.job_id)
    assert job.status == JobStatus.RUNNING
    assert job.started_at is not None


def test_mark_succeeded_sets_status_result_and_completed_at() -> None:
    """mark_succeeded transitions to SUCCEEDED, storing the result."""
    queue = InMemoryJobQueue()
    job = queue.enqueue("a", {})
    queue.mark_succeeded(job.job_id, {"ok": True})
    assert job.status == JobStatus.SUCCEEDED
    assert job.result == {"ok": True}
    assert job.completed_at is not None


def test_mark_failed_sets_status_error_and_completed_at() -> None:
    """mark_failed transitions to FAILED, storing the error message."""
    queue = InMemoryJobQueue()
    job = queue.enqueue("a", {})
    queue.mark_failed(job.job_id, "boom")
    assert job.status == JobStatus.FAILED
    assert job.error == "boom"
    assert job.completed_at is not None


@pytest.mark.parametrize("method_name", ["mark_running", "mark_succeeded", "mark_failed"])
def test_mark_methods_raise_for_an_unknown_job_id(method_name: str) -> None:
    """Every mark_* method raises JobNotFoundError for a nonexistent job_id."""
    queue = InMemoryJobQueue()
    method = getattr(queue, method_name)
    extra_arg: tuple[object, ...] = ("result",) if method_name != "mark_running" else ()
    with pytest.raises(JobNotFoundError):
        method("nonexistent", *extra_arg)
