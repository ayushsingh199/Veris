"""Tests for EmailClassificationTaskHandler."""

from __future__ import annotations

import pytest

from tests.evaluation.conftest import make_prompt
from veris.evaluation.tasks.email_classification import EmailClassificationTaskHandler
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.llm.models import ClassificationSchema


def test_load_dataset_returns_json_safe_dicts() -> None:
    """load_dataset returns the real golden dataset as plain dicts with an id key."""
    handler = EmailClassificationTaskHandler()

    records = handler.load_dataset(None)

    assert len(records) >= 90
    assert all("id" in record for record in records)
    assert all(isinstance(record["created_at"], str) for record in records)


def test_load_dataset_filters_by_version() -> None:
    """load_dataset(dataset_version) only returns matching records."""
    handler = EmailClassificationTaskHandler()

    records = handler.load_dataset("v1")

    assert all(record["dataset_version"] == "v1" for record in records)


def test_load_dataset_raises_for_unknown_version() -> None:
    """A dataset_version with no matching records raises DatasetNotFoundError."""
    handler = EmailClassificationTaskHandler()

    with pytest.raises(DatasetNotFoundError):
        handler.load_dataset("v99")


def test_record_id_extracts_id_field() -> None:
    """record_id reads the 'id' field."""
    handler = EmailClassificationTaskHandler()

    assert handler.record_id({"id": "email-042"}) == "email-042"


def test_expected_output_extracts_category_and_summary() -> None:
    """expected_output maps expected_category/expected_summary to category/summary."""
    handler = EmailClassificationTaskHandler()
    record = {"expected_category": "billing", "expected_summary": "A billing issue."}

    assert handler.expected_output(record) == {"category": "billing", "summary": "A billing issue."}


def test_build_request_targets_classification_schema() -> None:
    """build_request produces a CompletionRequest targeting ClassificationSchema."""
    handler = EmailClassificationTaskHandler()
    prompt = make_prompt(system_prompt="You classify emails.")
    record = {"email": "I was charged twice!"}

    request = handler.build_request(record, prompt, "gpt-4o-mini")

    assert request.response_schema is ClassificationSchema
    assert request.model == "gpt-4o-mini"
    assert request.system_prompt == "You classify emails."
    assert "I was charged twice!" in request.user_prompt


def test_build_request_embeds_few_shot_examples() -> None:
    """build_request embeds the prompt's few-shot examples in the user prompt."""
    handler = EmailClassificationTaskHandler()
    prompt = make_prompt(
        few_shot_examples=[{"input": "My card was billed twice", "output": "billing"}]
    )
    record = {"email": "target email text"}

    request = handler.build_request(record, prompt, "gpt-4o-mini")

    assert "My card was billed twice" in request.user_prompt
    assert "target email text" in request.user_prompt
