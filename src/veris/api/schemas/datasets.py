"""Golden dataset resource schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DatasetRecordResponse(BaseModel):
    """One golden dataset record."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Unique record identifier, e.g. 'email-001'.")
    email: str = Field(..., description="The raw customer support email text.")
    expected_category: str = Field(..., description="The ground-truth category.")
    expected_summary: str = Field(..., description="The ground-truth one-line summary.")
    difficulty: str = Field(..., description="How hard this record is to classify.")
    notes: str = Field(default="", description="Optional curator notes.")
    tags: list[str] = Field(default_factory=list, description="Freeform labels.")
    created_at: datetime = Field(..., description="Timezone-aware authoring timestamp.")
    dataset_version: str = Field(..., description="Dataset version identifier, e.g. 'v1'.")


class DatasetStatisticsResponse(BaseModel):
    """A computed health snapshot of the golden dataset."""

    model_config = ConfigDict(frozen=True)

    total_records: int = Field(..., description="Total records in the dataset.")
    category_distribution: dict[str, int] = Field(..., description="Category name -> record count.")
    difficulty_distribution: dict[str, int] = Field(
        ..., description="Difficulty level -> record count."
    )
    tag_distribution: dict[str, int] = Field(..., description="Tag -> record count.")
    duplicate_ids: list[str] = Field(..., description="Record ids that appear more than once.")
    records_missing_notes: int = Field(..., description="Records with blank curator notes.")
    health_score: float = Field(..., description="Overall dataset health, in [0.0, 1.0].")
