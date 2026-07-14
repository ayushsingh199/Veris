"""Tests for `JobRunner`."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from veris.jobs.exceptions import JobHandlerNotRegisteredError
from veris.jobs.models import Job
from veris.jobs.runner import JobRunner


def _make_job(job_type: str, payload: dict[str, Any] | None = None) -> Job:
    return Job(
        job_id="job-1", job_type=job_type, payload=payload or {}, created_at=datetime.now(UTC)
    )


async def test_execute_dispatches_to_the_registered_handler() -> None:
    """execute() calls the handler registered for the job's job_type with its payload."""
    runner = JobRunner()

    async def handler(payload: dict[str, Any]) -> dict[str, Any]:
        return {"received": payload}

    runner.register("greet", handler)
    result = await runner.execute(_make_job("greet", {"name": "veris"}))
    assert result == {"received": {"name": "veris"}}


async def test_execute_raises_for_an_unregistered_job_type() -> None:
    """execute() raises JobHandlerNotRegisteredError for an unknown job_type."""
    runner = JobRunner()
    with pytest.raises(JobHandlerNotRegisteredError):
        await runner.execute(_make_job("unregistered"))


def test_register_overwrites_an_existing_handler() -> None:
    """Registering the same job_type twice replaces the earlier handler."""
    runner = JobRunner()

    async def first(payload: dict[str, Any]) -> str:
        return "first"

    async def second(payload: dict[str, Any]) -> str:
        return "second"

    runner.register("job", first)
    runner.register("job", second)
    assert runner.registered_job_types() == ["job"]


def test_registered_job_types_is_sorted() -> None:
    """registered_job_types() returns names in sorted order, not registration order."""
    runner = JobRunner()

    async def handler(payload: dict[str, Any]) -> None:
        return None

    runner.register("zebra", handler)
    runner.register("apple", handler)
    assert runner.registered_job_types() == ["apple", "zebra"]
