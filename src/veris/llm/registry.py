"""Provider registry: maps provider names to `LLMClient` implementations.

Providers self-register by calling `register_provider()` at the bottom of
their own module (see `veris.llm.providers.mock` for an example). This
module and `factory.py` never need to change to add a new provider —
`veris.llm.providers.__init__` simply imports the new module.
"""

from __future__ import annotations

import logging

from veris.llm.base import LLMClient
from veris.llm.exceptions import ProviderNotRegisteredError

_LOGGER = logging.getLogger(__name__)

_REGISTRY: dict[str, type[LLMClient]] = {}


def register_provider(name: str, provider_cls: type[LLMClient]) -> None:
    """Register an `LLMClient` implementation under a provider name.

    Args:
        name: The provider name, e.g. 'openai'.
        provider_cls: The `LLMClient` subclass implementing that provider.

    Raises:
        ValueError: If `name` is blank, or `provider_cls` does not
            subclass `LLMClient`.
    """
    if not name or not name.strip():
        raise ValueError("provider name must not be blank")
    if not (isinstance(provider_cls, type) and issubclass(provider_cls, LLMClient)):
        raise ValueError(f"{provider_cls!r} must be a subclass of LLMClient")
    if name in _REGISTRY and _REGISTRY[name] is not provider_cls:
        _LOGGER.warning(
            "Overwriting LLM provider registration: %s (%s -> %s)",
            name,
            _REGISTRY[name].__name__,
            provider_cls.__name__,
        )
    _LOGGER.info("Registering LLM provider: %s -> %s", name, provider_cls.__name__)
    _REGISTRY[name] = provider_cls


def get_provider_class(name: str) -> type[LLMClient]:
    """Look up the `LLMClient` implementation registered under `name`.

    Args:
        name: The provider name, e.g. 'openai'.

    Returns:
        The registered `LLMClient` subclass.

    Raises:
        ProviderNotRegisteredError: If no provider is registered under `name`.
    """
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        _LOGGER.error("Unknown LLM provider requested: %s (known: %s)", name, sorted(_REGISTRY))
        raise ProviderNotRegisteredError(
            f"No LLM provider registered as {name!r}. Known providers: {sorted(_REGISTRY)}"
        ) from exc


def list_providers() -> list[str]:
    """Return the names of all currently registered providers.

    Returns:
        A sorted list of registered provider names.
    """
    return sorted(_REGISTRY)
