"""Application service: classify customer support emails using an LLM.

This is the only module that knows about "email classification" — it
composes the generic `LLMClient` (this phase) with `PromptLoader` (Phase 2)
and translates between the thin `ClassificationSchema` the LLM produces and
the rich `ClassificationResult` callers receive.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.llm.base import CompletionRequest, LLMClient
from veris.llm.exceptions import InvalidLLMResponse
from veris.llm.models import ClassificationResult, ClassificationSchema, EmailInput
from veris.llm.pricing import ModelPricing, calculate_cost
from veris.llm.tokenizer import Tokenizer
from veris.prompts.loader import PromptLoader
from veris.prompts.models import PromptConfig

_LOGGER = logging.getLogger(__name__)


def build_classification_user_prompt(prompt: PromptConfig, email_text: str) -> str:
    """Build the user-turn prompt for email classification, embedding few-shot examples.

    Shared between `CustomerSupportClassifier` and the `email_classification`
    evaluation task handler, so both exercise identical prompt formatting.

    Args:
        prompt: The prompt configuration providing few-shot examples.
        email_text: The raw email body to classify.

    Returns:
        The formatted user prompt string.
    """
    sections: list[str] = []
    if prompt.few_shot_examples:
        examples = "\n\n".join(
            f"Email:\n{example.input}\nCategory: {example.output}"
            for example in prompt.few_shot_examples
        )
        sections.append(f"Examples:\n\n{examples}")
    sections.append(f"Email:\n{email_text}")
    return "\n\n".join(sections)


class CustomerSupportClassifier:
    """Classifies customer support emails via an injected `LLMClient` and `PromptLoader`."""

    def __init__(
        self,
        *,
        llm_client: LLMClient,
        prompt_loader: PromptLoader,
        pricing: ModelPricing,
        tokenizer: Tokenizer,
        prompt_version: str | None = None,
    ) -> None:
        """Initialize the classifier.

        Args:
            llm_client: The LLM abstraction used to request completions.
            prompt_loader: Loads the versioned system prompt to use.
            pricing: Per-1,000-token pricing used to compute estimated cost.
            tokenizer: Used to log a pre-flight token estimate before calling the LLM.
            prompt_version: A specific prompt version to pin to, e.g. 'v1'.
                Defaults to None, meaning the latest available prompt is used.
        """
        self._llm_client = llm_client
        self._prompt_loader = prompt_loader
        self._pricing = pricing
        self._tokenizer = tokenizer
        self._prompt_version = prompt_version

    async def classify(self, email: EmailInput) -> ClassificationResult:
        """Classify a customer support email.

        Args:
            email: The email to classify.

        Returns:
            A `ClassificationResult` with the predicted category, summary,
            and provenance/telemetry for the request.

        Raises:
            PromptNotFoundError: If the configured (or latest) prompt cannot
                be found. Reuses `veris.prompts.exceptions.PromptNotFoundError`.
            LLMTimeoutError: If the LLM request times out.
            ProviderError: If the LLM provider returns a non-retryable failure.
            InvalidLLMResponse: If the LLM response fails validation.
        """
        prompt = self._load_prompt()
        user_prompt = build_classification_user_prompt(prompt, email.email_text)

        estimated_tokens = self._tokenizer.count(prompt.system_prompt + user_prompt)
        _LOGGER.info(
            "Classifying email: prompt_version=%s model=%s estimated_input_tokens=%d",
            prompt.version,
            prompt.model_name,
            estimated_tokens,
        )

        request = CompletionRequest(
            system_prompt=prompt.system_prompt,
            user_prompt=user_prompt,
            model=prompt.model_name,
            temperature=prompt.temperature,
            max_tokens=prompt.max_tokens,
            response_schema=ClassificationSchema,
        )
        response = await self._llm_client.complete(request)

        if not isinstance(response.parsed, ClassificationSchema):
            _LOGGER.error("LLM response was not a ClassificationSchema instance")
            raise InvalidLLMResponse("LLM response did not conform to ClassificationSchema")

        cost = calculate_cost(response.input_tokens, response.output_tokens, self._pricing)
        result = ClassificationResult(
            category=response.parsed.category,
            summary=response.parsed.summary,
            model_name=prompt.model_name,
            prompt_version=prompt.version,
            latency_ms=response.latency_ms,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            total_tokens=response.total_tokens,
            estimated_cost=cost,
            timestamp=datetime.now(UTC),
        )
        _LOGGER.info(
            "Classification complete: category=%s cost=$%.6f latency_ms=%.1f",
            result.category,
            result.estimated_cost,
            result.latency_ms,
        )
        return result

    def _load_prompt(self) -> PromptConfig:
        """Load the configured or latest prompt version.

        Returns:
            The `PromptConfig` to use for this classification.

        Raises:
            PromptNotFoundError: If the requested (or any) prompt is unavailable.
        """
        if self._prompt_version is not None:
            return self._prompt_loader.load(self._prompt_version)
        return self._prompt_loader.load_latest()
