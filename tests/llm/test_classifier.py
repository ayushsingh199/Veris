"""Tests for CustomerSupportClassifier, including real PromptLoader integration."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pydantic import BaseModel

from tests.llm.conftest import write_prompt
from veris.llm.classifier import CustomerSupportClassifier
from veris.llm.client import CompletionResponse, LLMClient
from veris.llm.exceptions import InvalidLLMResponse
from veris.llm.models import ClassificationSchema, EmailInput
from veris.llm.pricing import ModelPricing
from veris.llm.tokenizer import ApproximateTokenizer
from veris.prompts.exceptions import PromptNotFoundError
from veris.prompts.loader import PromptLoader
from veris.prompts.yaml_repository import YamlPromptRepository

_ZERO_PRICING = ModelPricing(input_per_1k=0.0, output_per_1k=0.0)


def _make_completion_response(
    *, category: str = "billing", summary: str = "A billing issue."
) -> CompletionResponse:
    return CompletionResponse(
        parsed=ClassificationSchema(category=category, summary=summary),
        input_tokens=100,
        output_tokens=20,
        total_tokens=120,
        latency_ms=250.0,
    )


def _make_classifier(
    tmp_path: Path,
    *,
    llm_client: LLMClient | None = None,
    pricing: ModelPricing = _ZERO_PRICING,
    prompt_version: str | None = None,
) -> CustomerSupportClassifier:
    loader = PromptLoader(YamlPromptRepository(tmp_path))
    client = llm_client or AsyncMock(spec=LLMClient)
    return CustomerSupportClassifier(
        llm_client=client,
        prompt_loader=loader,
        pricing=pricing,
        tokenizer=ApproximateTokenizer(),
        prompt_version=prompt_version,
    )


async def test_classify_returns_full_result(tmp_path: Path) -> None:
    """A successful classification returns a fully populated ClassificationResult."""
    write_prompt(tmp_path, "v1.yaml")
    llm_client = AsyncMock(spec=LLMClient)
    llm_client.complete.return_value = _make_completion_response()
    classifier = _make_classifier(
        tmp_path,
        llm_client=llm_client,
        pricing=ModelPricing(input_per_1k=0.00015, output_per_1k=0.0006),
    )

    result = await classifier.classify(EmailInput(email_text="I was charged twice!"))

    assert result.category == "billing"
    assert result.summary == "A billing issue."
    assert result.model_name == "gpt-4o-mini"
    assert result.prompt_version == "v1"
    assert result.input_tokens == 100
    assert result.output_tokens == 20
    assert result.total_tokens == 120
    assert result.latency_ms == 250.0
    assert result.estimated_cost == pytest.approx(100 / 1000 * 0.00015 + 20 / 1000 * 0.0006)
    assert result.timestamp.tzinfo is not None


async def test_classify_uses_latest_prompt_by_default(tmp_path: Path) -> None:
    """Without a pinned version, the classifier uses the newest prompt."""
    write_prompt(tmp_path, "v1.yaml")
    write_prompt(tmp_path, "v2.yaml", version="v2", created_at="2026-06-01T00:00:00Z")
    llm_client = AsyncMock(spec=LLMClient)
    llm_client.complete.return_value = _make_completion_response()
    classifier = _make_classifier(tmp_path, llm_client=llm_client)

    result = await classifier.classify(EmailInput(email_text="test"))

    assert result.prompt_version == "v2"


async def test_classify_respects_pinned_prompt_version(tmp_path: Path) -> None:
    """A pinned prompt_version overrides the 'latest' default."""
    write_prompt(tmp_path, "v1.yaml")
    write_prompt(tmp_path, "v2.yaml", version="v2", created_at="2026-06-01T00:00:00Z")
    llm_client = AsyncMock(spec=LLMClient)
    llm_client.complete.return_value = _make_completion_response()
    classifier = _make_classifier(tmp_path, llm_client=llm_client, prompt_version="v1")

    result = await classifier.classify(EmailInput(email_text="test"))

    assert result.prompt_version == "v1"


async def test_classify_propagates_prompt_not_found(tmp_path: Path) -> None:
    """When no prompts exist, PromptNotFoundError propagates without calling the LLM."""
    llm_client = AsyncMock(spec=LLMClient)
    classifier = _make_classifier(tmp_path, llm_client=llm_client)

    with pytest.raises(PromptNotFoundError):
        await classifier.classify(EmailInput(email_text="test"))

    llm_client.complete.assert_not_called()


async def test_classify_embeds_few_shot_examples_and_prompt_params(tmp_path: Path) -> None:
    """The completion request carries few-shot examples and prompt-driven parameters."""
    write_prompt(tmp_path, "v1.yaml")
    llm_client = AsyncMock(spec=LLMClient)
    llm_client.complete.return_value = _make_completion_response()
    classifier = _make_classifier(tmp_path, llm_client=llm_client)

    await classifier.classify(EmailInput(email_text="My card was billed twice"))

    request = llm_client.complete.call_args.args[0]
    assert "I was double charged" in request.user_prompt
    assert "My card was billed twice" in request.user_prompt
    assert request.response_schema is ClassificationSchema
    assert request.model == "gpt-4o-mini"
    assert request.temperature == 0.2
    assert request.max_tokens == 64


async def test_classify_without_few_shot_examples_omits_examples_section(tmp_path: Path) -> None:
    """A prompt with no few-shot examples produces a user prompt with no 'Examples:' section."""
    write_prompt(tmp_path, "v1.yaml", few_shot_examples=[])
    llm_client = AsyncMock(spec=LLMClient)
    llm_client.complete.return_value = _make_completion_response()
    classifier = _make_classifier(tmp_path, llm_client=llm_client)

    await classifier.classify(EmailInput(email_text="A plain question."))

    request = llm_client.complete.call_args.args[0]
    assert "Examples:" not in request.user_prompt
    assert "A plain question." in request.user_prompt


async def test_classify_raises_invalid_response_for_wrong_parsed_type(tmp_path: Path) -> None:
    """A response parsed into the wrong schema type raises InvalidLLMResponse."""

    class _UnexpectedSchema(BaseModel):
        note: str = "not a classification"

    write_prompt(tmp_path, "v1.yaml")
    llm_client = AsyncMock(spec=LLMClient)
    llm_client.complete.return_value = CompletionResponse(
        parsed=_UnexpectedSchema(),
        input_tokens=1,
        output_tokens=1,
        total_tokens=2,
        latency_ms=1.0,
    )
    classifier = _make_classifier(tmp_path, llm_client=llm_client)

    with pytest.raises(InvalidLLMResponse):
        await classifier.classify(EmailInput(email_text="test"))
