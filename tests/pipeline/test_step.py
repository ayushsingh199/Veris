"""Tests for the `PipelineStep` interface."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_context
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep


class _NoOpStep(PipelineStep):
    """A minimal concrete step used to test the interface contract."""

    name = "noop"

    async def run(self, context: PipelineContext) -> PipelineContext:
        return context


def test_cannot_instantiate_abstract_step_directly() -> None:
    """PipelineStep itself cannot be constructed; it has no `run` implementation."""
    with pytest.raises(TypeError):
        PipelineStep()  # type: ignore[abstract]


def test_required_defaults_to_true() -> None:
    """A step that doesn't override `required` is required by default."""
    assert _NoOpStep.required is True


async def test_concrete_step_runs_and_returns_context() -> None:
    """A concrete step's run() returns the (possibly mutated) context."""
    step = _NoOpStep()
    context = make_context()
    result = await step.run(context)
    assert result is context
