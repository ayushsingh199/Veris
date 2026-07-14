"""Tests for `veris.jobs.models`."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from veris.jobs.models import Job, JobStatus


def _make_job(**overrides: Any) -> Job:
    data: dict[str, Any] = {
        "job_id": "job-1",
        "job_type": "evaluation",
        "created_at": datetime.now(UTC),
    }
    data.update(overrides)
    return Job(**data)


def test_job_defaults_to_pending_with_no_result_or_timestamps() -> None:
    """A freshly constructed Job starts PENDING with everything else unset."""
    job = _make_job()
    assert job.status == JobStatus.PENDING
    assert job.result is None
    assert job.error is None
    assert job.started_at is None
    assert job.completed_at is None
    assert job.payload == {}


def test_job_rejects_a_blank_job_id() -> None:
    """A blank job_id fails validation."""
    with pytest.raises(ValueError):
        _make_job(job_id="  ")


def test_job_rejects_a_blank_job_type() -> None:
    """A blank job_type fails validation."""
    with pytest.raises(ValueError):
        _make_job(job_type="")


def test_job_is_mutable_via_assignment() -> None:
    """Job fields can be updated in place (validate_assignment)."""
    job = _make_job()
    job.status = JobStatus.RUNNING
    assert job.status == JobStatus.RUNNING


def test_job_status_values_are_the_documented_strings() -> None:
    """JobStatus members' .value is the documented lowercase string."""
    assert JobStatus.PENDING.value == "pending"
    assert JobStatus.RUNNING.value == "running"
    assert JobStatus.SUCCEEDED.value == "succeeded"
    assert JobStatus.FAILED.value == "failed"
