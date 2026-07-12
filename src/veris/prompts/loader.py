"""Application-level prompt loading service with caching and logging."""

from __future__ import annotations

import logging

from veris.prompts.exceptions import PromptError
from veris.prompts.models import PromptConfig
from veris.prompts.repository import PromptRepository

_LOGGER = logging.getLogger(__name__)


class PromptLoader:
    """Loads versioned prompts through an injected `PromptRepository`.

    Adds an in-memory cache and structured logging on top of whatever
    storage-specific `PromptRepository` implementation it is given, so
    callers never need to know whether prompts live in YAML files, a
    database, or elsewhere.
    """

    def __init__(self, repository: PromptRepository) -> None:
        """Initialize the loader.

        Args:
            repository: The storage adapter used to fetch prompt configs.
        """
        self._repository = repository
        self._cache: dict[str, PromptConfig] = {}
        self._latest_cache: PromptConfig | None = None

    def load(self, version: str) -> PromptConfig:
        """Load a prompt by exact version, using the cache when possible.

        Args:
            version: The version identifier to load, e.g. 'v1'.

        Returns:
            The requested `PromptConfig`.

        Raises:
            PromptNotFoundError: If the version does not exist.
            PromptParsingError: If the underlying file is invalid YAML.
            PromptValidationError: If the underlying prompt fails validation.
        """
        if version in self._cache:
            _LOGGER.debug("Cache hit for prompt version=%s", version)
            return self._cache[version]

        _LOGGER.info("Loading prompt version=%s", version)
        try:
            config = self._repository.get(version)
        except PromptError:
            _LOGGER.exception("Failed to load prompt version=%s", version)
            raise
        self._cache[version] = config
        return config

    def load_latest(self) -> PromptConfig:
        """Load the most recently created prompt, using the cache when possible.

        Returns:
            The latest `PromptConfig` by `created_at`.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """
        if self._latest_cache is not None:
            _LOGGER.debug("Cache hit for latest prompt version=%s", self._latest_cache.version)
            return self._latest_cache

        _LOGGER.info("Loading latest prompt")
        try:
            config = self._repository.get_latest()
        except PromptError:
            _LOGGER.exception("Failed to load latest prompt")
            raise
        self._latest_cache = config
        self._cache.setdefault(config.version, config)
        return config

    def list_versions(self) -> list[str]:
        """List all available prompt versions.

        Returns:
            A list of version identifiers, e.g. `['v1', 'v2']`.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """
        _LOGGER.info("Listing available prompt versions")
        try:
            return self._repository.list_versions()
        except PromptError:
            _LOGGER.exception("Failed to list prompt versions")
            raise
