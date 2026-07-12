"""Abstract prompt storage interface — the "port" in clean architecture.

Concrete adapters (YAML files today, potentially a database or remote
service later) implement this interface so that application-layer code
such as `PromptLoader` never depends on a specific storage technology.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.prompts.models import PromptConfig


class PromptRepository(ABC):
    """Storage-agnostic interface for retrieving versioned prompts."""

    @abstractmethod
    def get(self, version: str) -> PromptConfig:
        """Return the prompt configuration for an exact version.

        Args:
            version: The version identifier to retrieve, e.g. 'v1'.

        Returns:
            The matching `PromptConfig`.

        Raises:
            PromptNotFoundError: If no prompt with that version exists.
        """

    @abstractmethod
    def get_latest(self) -> PromptConfig:
        """Return the most recently created prompt configuration.

        Returns:
            The `PromptConfig` with the greatest `created_at` timestamp.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """

    @abstractmethod
    def list_versions(self) -> list[str]:
        """Return all available prompt version identifiers.

        Returns:
            A list of version strings, e.g. `['v1', 'v2']`.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """
