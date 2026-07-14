"""`LoadPromptStep`: confirms the requested prompt version is available.

Deliberately duplicates part of what `EvaluationRunner.run()` does
internally (it also loads the prompt) — not the loading *mechanism*, which
still lives entirely in `PromptLoader`/`YamlPromptRepository`, but the act
of checking it up front. This buys two things a pipeline needs that a bare
`EvaluationRunner` call doesn't: a step name that shows up as "load_prompt"
(not "evaluation") in CI logs when it's the actual problem, and a
fail-fast check before the (much more expensive) `EvaluationStep` runs.
"""

from __future__ import annotations

import logging

from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep
from veris.prompts import create_default_prompt_loader
from veris.prompts.loader import PromptLoader

_LOGGER = logging.getLogger(__name__)


class LoadPromptStep(PipelineStep):
    """Confirms the pipeline's requested (or latest) prompt version loads successfully."""

    name = "load_prompt"
    required = True

    def __init__(self, prompt_loader: PromptLoader | None = None) -> None:
        """Initialize the step.

        Args:
            prompt_loader: Loads prompt versions. Defaults to the default
                YAML-backed `PromptLoader`.
        """
        self._prompt_loader = prompt_loader or create_default_prompt_loader()

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Load the task's requested prompt version (or the latest one).

        Args:
            context: The pipeline state so far.

        Returns:
            `context` with `resolved_prompt_version` set.

        Raises:
            PromptNotFoundError: If the requested (or any) prompt is unavailable.
            PromptParsingError: If the underlying file is invalid YAML.
            PromptValidationError: If the underlying prompt fails validation.
        """
        version = context.task.prompt_version
        prompt = self._prompt_loader.load(version) if version else self._prompt_loader.load_latest()
        context.resolved_prompt_version = prompt.version
        _LOGGER.info("Prompt resolved: version=%s", prompt.version)
        return context
