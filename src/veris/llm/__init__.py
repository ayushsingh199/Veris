"""Production LLM layer: provider-agnostic completions and email classification."""

from __future__ import annotations

from openai import AsyncOpenAI

from veris.llm.classifier import CustomerSupportClassifier
from veris.llm.client import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings, get_llm_settings
from veris.llm.exceptions import (
    InvalidLLMResponse,
    LLMError,
    LLMTimeoutError,
    ProviderError,
    RetryLimitExceeded,
)
from veris.llm.models import Category, ClassificationResult, ClassificationSchema, EmailInput
from veris.llm.openai_client import OpenAIClient
from veris.llm.pricing import ModelPricing, calculate_cost, pricing_from_settings
from veris.llm.tokenizer import ApproximateTokenizer, Tokenizer
from veris.prompts import create_default_prompt_loader

__all__ = [
    "ApproximateTokenizer",
    "Category",
    "ClassificationResult",
    "ClassificationSchema",
    "CompletionRequest",
    "CompletionResponse",
    "CustomerSupportClassifier",
    "EmailInput",
    "InvalidLLMResponse",
    "LLMClient",
    "LLMError",
    "LLMSettings",
    "LLMTimeoutError",
    "ModelPricing",
    "OpenAIClient",
    "ProviderError",
    "RetryLimitExceeded",
    "Tokenizer",
    "calculate_cost",
    "create_default_classifier",
    "get_llm_settings",
    "pricing_from_settings",
]


def create_default_classifier(settings: LLMSettings | None = None) -> CustomerSupportClassifier:
    """Compose a `CustomerSupportClassifier` from default settings.

    This is the composition root for the common case: it wires an
    `OpenAIClient` (reading `OPENAI_API_KEY` from the environment via the
    SDK's own convention) and the default YAML-backed `PromptLoader` into a
    ready-to-use classifier.

    Args:
        settings: LLM configuration to use. Defaults to the cached,
            environment-driven `LLMSettings`.

    Returns:
        A ready-to-use `CustomerSupportClassifier`.
    """
    resolved_settings = settings or get_llm_settings()
    sdk_client = AsyncOpenAI(timeout=resolved_settings.timeout_seconds)
    llm_client = OpenAIClient(
        sdk_client=sdk_client,
        timeout_seconds=resolved_settings.timeout_seconds,
        max_retries=resolved_settings.max_retries,
        base_backoff_seconds=resolved_settings.base_backoff_seconds,
    )
    return CustomerSupportClassifier(
        llm_client=llm_client,
        prompt_loader=create_default_prompt_loader(),
        pricing=pricing_from_settings(resolved_settings),
        tokenizer=ApproximateTokenizer(),
        prompt_version=resolved_settings.prompt_version,
    )
