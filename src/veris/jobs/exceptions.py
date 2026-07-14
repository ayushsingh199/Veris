"""Exceptions raised by the background job system."""

from __future__ import annotations


class JobError(Exception):
    """Base exception for every error raised by `veris.jobs`."""


class JobNotFoundError(JobError):
    """Raised when a `job_id` has no matching `Job`."""


class JobHandlerNotRegisteredError(JobError):
    """Raised when a job's `job_type` has no handler registered with the `JobRunner`."""
