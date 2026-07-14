"""Tests for `veris.jobs`'s composition roots."""

from __future__ import annotations

from veris.jobs import create_default_job_queue, create_default_job_runner
from veris.jobs.memory_queue import InMemoryJobQueue


def test_create_default_job_queue_returns_an_in_memory_queue() -> None:
    """The zero-config default job queue backend is in-process."""
    assert isinstance(create_default_job_queue(), InMemoryJobQueue)


def test_create_default_job_runner_registers_every_built_in_handler() -> None:
    """The default runner has evaluation/reporting/notification/drift handlers registered."""
    runner = create_default_job_runner()
    assert runner.registered_job_types() == ["drift", "evaluation", "notification", "reporting"]
