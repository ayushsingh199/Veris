"""`PromptService`: application-service wrapper over `PromptLoader`.

Composes the unchanged Phase 2 `PromptLoader` exactly as every other
service composes its underlying engine — no version-listing or YAML
parsing logic is duplicated here.
"""

from __future__ import annotations

import logging

from veris.prompts.loader import PromptLoader
from veris.prompts.models import PromptConfig

_LOGGER = logging.getLogger(__name__)


class PromptService:
    """Lists and retrieves versioned prompts for the API layer."""

    def __init__(self, prompt_loader: PromptLoader) -> None:
        """Initialize the service.

        Args:
            prompt_loader: Loads prompt versions.
        """
        self._prompt_loader = prompt_loader

    def list_prompts(self) -> list[PromptConfig]:
        """List every available prompt version, newest first.

        Returns:
            Every `PromptConfig`, ordered by `created_at` descending.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """
        versions = self._prompt_loader.list_versions()
        configs = [self._prompt_loader.load(version) for version in versions]
        return sorted(configs, key=lambda config: config.created_at, reverse=True)

    def get_prompt(self, version: str) -> PromptConfig:
        """Retrieve one prompt version.

        Args:
            version: The version identifier to retrieve, e.g. 'v1'.

        Returns:
            The matching `PromptConfig`.

        Raises:
            PromptNotFoundError: If no prompt with that version exists.
        """
        return self._prompt_loader.load(version)
