"""Domain model for a single golden dataset record.

`expected_category` reuses `veris.llm.models.Category` rather than
redefining the same closed set of categories in a second place — the
golden dataset exists specifically to evaluate email classification, so
depending on that type here is intentional, not incidental coupling.
"""

from __future__ import annotations

from datetime import datetime
from re import fullmatch
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.llm.models import Category

Difficulty = Literal["easy", "medium", "hard"]

_DATASET_VERSION_PATTERN = r"v[0-9]+"


class EmailRecord(BaseModel):
    """A single, hand-authored, ground-truth customer support email record."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Unique record identifier, e.g. 'email-001'.")
    email: str = Field(..., description="The raw customer support email text.")
    expected_category: Category = Field(..., description="The ground-truth category.")
    expected_summary: str = Field(..., description="The ground-truth one-line summary.")
    difficulty: Difficulty = Field(..., description="How hard this record is to classify.")
    notes: str = Field(
        default="", description="Optional curator notes, e.g. why this is an edge case."
    )
    tags: list[str] = Field(
        default_factory=list, description="Freeform labels, e.g. 'typo', 'sarcasm', 'emoji'."
    )
    created_at: datetime = Field(..., description="Timezone-aware authoring timestamp.")
    dataset_version: str = Field(..., description="Dataset version identifier, e.g. 'v1'.")

    @field_validator("id", "email", "expected_summary")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject required text fields that are empty or whitespace-only.

        Args:
            value: The raw field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
        return value

    @field_validator("dataset_version")
    @classmethod
    def _validate_dataset_version_format(cls, value: str) -> str:
        """Ensure the dataset version follows the `vN` convention.

        Args:
            value: The raw `dataset_version` field value.

        Returns:
            The validated version string.

        Raises:
            ValueError: If the value does not match `v` followed by digits.
        """
        if not fullmatch(_DATASET_VERSION_PATTERN, value):
            raise ValueError(
                f"dataset_version must match pattern '{_DATASET_VERSION_PATTERN}' "
                f"(e.g. 'v1'), got {value!r}"
            )
        return value

    @field_validator("created_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the creation timestamp is timezone-aware.

        Args:
            value: The parsed `created_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("created_at must be timezone-aware (include a UTC offset)")
        return value

    @field_validator("tags")
    @classmethod
    def _validate_tags(cls, value: list[str]) -> list[str]:
        """Reject blank or duplicate tags within a single record.

        Args:
            value: The raw `tags` field value.

        Returns:
            The validated tag list.

        Raises:
            ValueError: If any tag is blank, or the same tag appears twice.
        """
        if any(not tag.strip() for tag in value):
            raise ValueError("tags must not be blank")
        if len(value) != len(set(value)):
            raise ValueError(f"tags must not contain duplicates, got {value}")
        return value
