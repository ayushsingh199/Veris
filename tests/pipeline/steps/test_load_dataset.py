"""Tests for `LoadDatasetStep`."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.golden_dataset.conftest import write_dataset
from tests.pipeline.conftest import make_context
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.golden_dataset.json_repository import JsonGoldenDatasetRepository
from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.pipeline.steps.load_dataset import LoadDatasetStep


def _record(record_id: str) -> dict[str, Any]:
    return {
        "id": record_id,
        "email": "Sample email body for drift-free testing.",
        "expected_category": "billing",
        "expected_summary": "A short summary.",
        "difficulty": "easy",
        "notes": "",
        "tags": [],
        "created_at": datetime(2026, 1, 1, tzinfo=UTC).isoformat(),
        "dataset_version": "v1",
    }


def _make_loader(directory: Path, count: int) -> GoldenDatasetLoader:
    directory.mkdir(parents=True, exist_ok=True)
    write_dataset(directory, "v1.json", [_record(f"email-{i}") for i in range(count)])
    return GoldenDatasetLoader(JsonGoldenDatasetRepository(directory))


def test_defaults_are_required_and_named() -> None:
    """LoadDatasetStep is required and named 'load_dataset'."""
    step = LoadDatasetStep()
    assert step.name == "load_dataset"
    assert step.required is True


async def test_records_the_dataset_size(tmp_path: Path) -> None:
    """A successful load sets dataset_record_count to the number of records."""
    loader = _make_loader(tmp_path / "golden_dataset", 5)
    step = LoadDatasetStep(loader)
    result = await step.run(make_context())
    assert result.dataset_record_count == 5


async def test_raises_when_dataset_is_missing(tmp_path: Path) -> None:
    """An empty dataset directory raises DatasetNotFoundError."""
    empty_dir = tmp_path / "empty_golden_dataset"
    empty_dir.mkdir()
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(empty_dir))
    step = LoadDatasetStep(loader)
    with pytest.raises(DatasetNotFoundError):
        await step.run(make_context())
