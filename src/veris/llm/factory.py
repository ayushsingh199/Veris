"""LLMFactory: constructs `LLMClient` instances from configuration.

The rest of the application must never instantiate a provider class
directly — always go through `LLMFactory.create()`. This is the only
module (besides `providers/__init__.py` itself) that needs to know
providers exist at all.
"""

from __future__ import annotations

import logging

from veris.llm import providers as _providers  # noqa: F401  (triggers provider self-registration)
from veris.llm.base import LLMClient
from veris.llm.config import LLMSettings, get_llm_settings
from veris.llm.registry import get_provider_class

_LOGGER = logging.getLogger(__name__)


class LLMFactory:
    """Builds configured `LLMClient` instances by provider name."""

    def __init__(self, settings: LLMSettings | None = None) -> None:
        """Initialize the factory.

        Args:
            settings: LLM configuration to use when constructing providers.
                Defaults to the cached, environment-driven `LLMSettings`.
        """
        self._settings = settings or get_llm_settings()

    def create(self, provider_name: str | None = None) -> LLMClient:
        """Construct an `LLMClient` for the given (or configured) provider.

        Args:
            provider_name: A registered provider name, e.g. 'openai',
                'anthropic', or 'mock'. Defaults to `self._settings.provider`.

        Returns:
            A ready-to-use `LLMClient` implementation.

        Raises:
            ProviderNotRegisteredError: If no provider is registered under
                the resolved name.
        """
        name = provider_name or self._settings.provider
        _LOGGER.info("Creating LLM provider: %s", name)
        provider_cls = get_provider_class(name)
        return provider_cls.from_settings(self._settings)
