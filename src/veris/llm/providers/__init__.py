"""LLM provider implementations.

Importing this package triggers each provider module's self-registration
into `veris.llm.registry`. Adding a new provider means adding a module here
and importing it below — `registry.py` and `factory.py` never change.
"""

from __future__ import annotations

from veris.llm.providers import anthropic, mock, openai

__all__ = ["anthropic", "mock", "openai"]
