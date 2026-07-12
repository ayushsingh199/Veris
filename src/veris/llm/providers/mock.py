"""Deterministic, dependency-free mock LLM provider.

Used as the default provider (see `LLMSettings.provider`) for local
development and the entire test suite — no network access, SDK, or API key
is ever required. Given the same request, it always returns the same
response, which makes tests reproducible.
"""

from __future__ import annotations

import hashlib
import logging
import time
from typing import Any, Literal, get_args, get_origin

from pydantic import BaseModel, ValidationError

from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.exceptions import InvalidLLMResponse
from veris.llm.registry import register_provider

_LOGGER = logging.getLogger(__name__)


def _deterministic_value(seed: str, field_name: str, annotation: Any) -> Any:
    """Derive a deterministic value for one field of a response schema.

    Args:
        seed: A string that determines the output (typically the request's
            user prompt), so the same input always produces the same value.
        field_name: The schema field name, mixed into the hash so different
            fields on the same request get different values.
        annotation: The field's type annotation.

    Returns:
        A deterministic value matching `annotation` as closely as possible.

    Raises:
        InvalidLLMResponse: If `annotation` is not one of the supported
            primitive types or a `Literal` of strings.
    """
    digest = hashlib.sha256(f"{seed}:{field_name}".encode()).hexdigest()
    digest_int = int(digest[:16], 16)

    if get_origin(annotation) is Literal:
        options = get_args(annotation)
        return options[digest_int % len(options)]
    if annotation is str:
        return f"mock-{field_name}-{digest[:8]}"
    if annotation is int:
        return digest_int % 1000
    if annotation is float:
        return round((digest_int % 1000) / 100, 2)
    if annotation is bool:
        return digest_int % 2 == 0

    raise InvalidLLMResponse(
        f"MockProvider cannot generate a deterministic value for field "
        f"{field_name!r} of type {annotation!r}. Supported types: str, int, "
        f"float, bool, and string Literal."
    )


class MockProvider(LLMClient):
    """A deterministic `LLMClient` that never makes a network call.

    The response is derived from a hash of the request's user prompt and
    each field of `request.response_schema`, so the same input always
    produces the same output.
    """

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> MockProvider:
        """Construct a `MockProvider`.

        Args:
            settings: LLM configuration. Unused: the mock provider needs no
                credentials, network configuration, or retry policy.

        Returns:
            A new `MockProvider` instance.
        """
        return cls()

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Return a deterministic, schema-valid completion.

        Args:
            request: The prompts, model parameters, and response schema.

        Returns:
            A `CompletionResponse` with a deterministically generated,
            schema-valid parsed result and synthetic usage/latency figures.

        Raises:
            InvalidLLMResponse: If `request.response_schema` has a field
                type this provider cannot generate a value for.
        """
        _LOGGER.info("Mock completion requested: model=%s", request.model)
        start = time.perf_counter()

        parsed = self._build_response(request)

        latency_ms = (time.perf_counter() - start) * 1000
        input_tokens = max(1, len(request.system_prompt + request.user_prompt) // 4)
        output_tokens = max(1, len(str(parsed)) // 4)
        _LOGGER.info(
            "Mock completion produced: input_tokens=%d output_tokens=%d",
            input_tokens,
            output_tokens,
        )
        return CompletionResponse(
            parsed=parsed,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            latency_ms=latency_ms,
        )

    def _build_response(self, request: CompletionRequest) -> BaseModel:
        """Construct a deterministic instance of `request.response_schema`.

        Args:
            request: The completion request carrying the target schema.

        Returns:
            A validated instance of `request.response_schema`.

        Raises:
            InvalidLLMResponse: If a field's type is unsupported, or the
                generated values fail the schema's own validation.
        """
        schema = request.response_schema
        seed = request.user_prompt
        values = {
            name: _deterministic_value(seed, name, field.annotation)
            for name, field in schema.model_fields.items()
        }
        try:
            return schema.model_validate(values)
        except ValidationError as exc:
            _LOGGER.error("MockProvider generated values failed schema validation: %s", exc)
            raise InvalidLLMResponse(
                f"MockProvider could not construct a valid {schema.__name__}: {exc}"
            ) from exc


register_provider("mock", MockProvider)
