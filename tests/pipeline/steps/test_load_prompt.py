"""Tests for `LoadPromptStep`."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_context, make_task
from veris.pipeline.steps.load_prompt import LoadPromptStep
from veris.prompts.exceptions import PromptNotFoundError
from veris.prompts.loader import PromptLoader


def test_defaults_are_required_and_named() -> None:
    """LoadPromptStep is required and named 'load_prompt'."""
    step = LoadPromptStep()
    assert step.name == "load_prompt"
    assert step.required is True


async def test_resolves_pinned_prompt_version(prompt_loader: PromptLoader) -> None:
    """A task with an explicit prompt_version loads exactly that version."""
    step = LoadPromptStep(prompt_loader)
    context = make_context(task=make_task(prompt_version="v1"))
    result = await step.run(context)
    assert result.resolved_prompt_version == "v1"


async def test_resolves_latest_when_no_version_requested(prompt_loader: PromptLoader) -> None:
    """A task with prompt_version=None loads the latest available prompt."""
    step = LoadPromptStep(prompt_loader)
    context = make_context(task=make_task(prompt_version=None))
    result = await step.run(context)
    assert result.resolved_prompt_version == "v1"


async def test_raises_for_unknown_pinned_version(prompt_loader: PromptLoader) -> None:
    """A task pinned to a version with no matching file raises."""
    step = LoadPromptStep(prompt_loader)
    context = make_context(task=make_task(prompt_version="v99"))
    with pytest.raises(PromptNotFoundError):
        await step.run(context)


async def test_returns_the_same_context_instance(prompt_loader: PromptLoader) -> None:
    """The step mutates and returns the same context object it was given."""
    step = LoadPromptStep(prompt_loader)
    context = make_context()
    result = await step.run(context)
    assert result is context
