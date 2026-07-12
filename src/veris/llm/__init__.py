"""Production LLM layer: provider-agnostic completions and email classification."""

from __future__ import annotations

from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.classifier import CustomerSupportClassifier
from veris.llm.config import LLMSettings, get_llm_settings
from veris.llm.exceptions import (
    InvalidLLMResponse,
    LLMError,
    LLMTimeoutError,
    ProviderError,
    ProviderNotRegisteredError,
    RetryLimitExceeded,
)
from veris.llm.factory import LLMFactory
from veris.llm.models import Category, ClassificationResult, ClassificationSchema, EmailInput
from veris.llm.pricing import ModelPricing, calculate_cost, pricing_from_settings
from veris.llm.registry import list_providers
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
    "LLMFactory",
    "LLMSettings",
    "LLMTimeoutError",
    "ModelPricing",
    "ProviderError",
    "ProviderNotRegisteredError",
    "RetryLimitExceeded",
    "Tokenizer",
    "calculate_cost",
    "create_default_classifier",
    "get_llm_settings",
    "list_providers",
    "pricing_from_settings",
]


def create_default_classifier(settings: LLMSettings | None = None) -> CustomerSupportClassifier:
    """Compose a `CustomerSupportClassifier` from default settings.

    This is the composition root for the common case: it uses `LLMFactory`
    to build the configured provider (`LLMSettings.provider`, 'mock' by
    default) and wires it with the default YAML-backed `PromptLoader` into
    a ready-to-use classifier.

    Args:
        settings: LLM configuration to use. Defaults to the cached,
            environment-driven `LLMSettings`.

    Returns:
        A ready-to-use `CustomerSupportClassifier`.
    """
    resolved_settings = settings or get_llm_settings()
    llm_client = LLMFactory(resolved_settings).create()
    return CustomerSupportClassifier(
        llm_client=llm_client,
        prompt_loader=create_default_prompt_loader(),
        pricing=pricing_from_settings(resolved_settings),
        tokenizer=ApproximateTokenizer(),
        prompt_version=resolved_settings.prompt_version,
    )
