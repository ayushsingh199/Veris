"""Typed exceptions for the CI/CD pipeline layer.

Mirrors every other subsystem's `exceptions.py`: one common `PipelineError`
base, plus subclasses for genuine failure scenarios a caller might want to
catch by type. Ordinary constructor validation (a blank token, an invalid
threshold) still raises plain `ValueError`, exactly like `WebhookChannel`
and `AbsoluteMetricThresholdPolicy` do elsewhere in Veris.
"""

from __future__ import annotations


class PipelineError(Exception):
    """Base class for all pipeline errors."""


class MissingStepOutputError(PipelineError):
    """Raised when a `PipelineStep` requires another step's output that was never populated.

    Every step is independently constructible and testable on its own, so
    running one out of the order `Pipeline` normally enforces (e.g.
    `RegressionStep` before `EvaluationStep`) is a caller bug, not a data
    problem — it is surfaced immediately as a clear, typed error rather than
    an `AttributeError` deep inside the step's logic.
    """
