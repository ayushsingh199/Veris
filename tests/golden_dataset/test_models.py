"""Tests for EmailRecord validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest
from pydantic import ValidationError

from veris.golden_dataset.models import EmailRecord


def test_valid_record_parses(valid_record_data: dict[str, Any]) -> None:
    """A well-formed mapping parses into a fully populated EmailRecord."""
    record = EmailRecord.model_validate(valid_record_data)

    assert record.id == "email-001"
    assert record.expected_category == "billing"
    assert record.tags == ["duplicate-charge"]


def test_notes_and_tags_default_when_omitted(valid_record_data: dict[str, Any]) -> None:
    """notes defaults to '' and tags defaults to [] when omitted."""
    del valid_record_data["notes"]
    del valid_record_data["tags"]

    record = EmailRecord.model_validate(valid_record_data)

    assert record.notes == ""
    assert record.tags == []


@pytest.mark.parametrize(
    "missing_field",
    [
        "id",
        "email",
        "expected_category",
        "expected_summary",
        "difficulty",
        "created_at",
        "dataset_version",
    ],
)
def test_missing_required_field_raises(
    valid_record_data: dict[str, Any], missing_field: str
) -> None:
    """Every required field is enforced by validation."""
    del valid_record_data[missing_field]

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


@pytest.mark.parametrize("email_text", ["", "   "])
def test_rejects_empty_email(valid_record_data: dict[str, Any], email_text: str) -> None:
    """A blank email body is rejected."""
    valid_record_data["email"] = email_text

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


def test_rejects_blank_summary(valid_record_data: dict[str, Any]) -> None:
    """A blank expected_summary is rejected."""
    valid_record_data["expected_summary"] = "   "

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


def test_rejects_blank_id(valid_record_data: dict[str, Any]) -> None:
    """A blank id is rejected."""
    valid_record_data["id"] = ""

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


@pytest.mark.parametrize("category", ["invoice", "spam", "BILLING", ""])
def test_rejects_unknown_category(valid_record_data: dict[str, Any], category: str) -> None:
    """Categories outside the supported set are rejected."""
    valid_record_data["expected_category"] = category

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


@pytest.mark.parametrize("difficulty", ["trivial", "extreme", ""])
def test_rejects_unknown_difficulty(valid_record_data: dict[str, Any], difficulty: str) -> None:
    """Difficulties outside the supported set are rejected."""
    valid_record_data["difficulty"] = difficulty

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


@pytest.mark.parametrize("version", ["1", "version1", "v", "v1.0", "V1", ""])
def test_rejects_invalid_dataset_version_format(
    valid_record_data: dict[str, Any], version: str
) -> None:
    """dataset_version must match the 'vN' convention."""
    valid_record_data["dataset_version"] = version

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


def test_rejects_naive_timestamp(valid_record_data: dict[str, Any]) -> None:
    """A timestamp without a UTC offset is rejected."""
    valid_record_data["created_at"] = datetime(2026, 1, 1)

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


def test_rejects_blank_tag(valid_record_data: dict[str, Any]) -> None:
    """A blank tag in the tags list is rejected."""
    valid_record_data["tags"] = ["valid-tag", "  "]

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


def test_rejects_duplicate_tags(valid_record_data: dict[str, Any]) -> None:
    """Duplicate tags within one record are rejected."""
    valid_record_data["tags"] = ["typo", "typo"]

    with pytest.raises(ValidationError):
        EmailRecord.model_validate(valid_record_data)


def test_record_is_immutable(valid_record_data: dict[str, Any]) -> None:
    """EmailRecord instances cannot be mutated after construction."""
    record = EmailRecord.model_validate(valid_record_data)

    with pytest.raises(ValidationError):
        record.id = "email-999"  # type: ignore[misc]
