"""Tests for GoldenDatasetLoader: caching, filtering, sampling, and statistics."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from tests.golden_dataset.conftest import write_dataset
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.golden_dataset.json_repository import JsonGoldenDatasetRepository
from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.golden_dataset.repository import GoldenDatasetRepository


def _record(record_id: str, valid_record_data: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    data = dict(valid_record_data)
    data["id"] = record_id
    data.update(overrides)
    return data


def _write_sample_dataset(tmp_path: Path, valid_record_data: dict[str, Any]) -> None:
    write_dataset(
        tmp_path,
        "v1.json",
        [
            _record(
                "email-001",
                valid_record_data,
                difficulty="easy",
                tags=["billing", "short"],
            ),
            _record(
                "email-002",
                valid_record_data,
                expected_category="technical",
                difficulty="hard",
                tags=["bug"],
            ),
            _record(
                "email-003",
                valid_record_data,
                expected_category="account",
                difficulty="medium",
                tags=["billing", "lockout"],
            ),
        ],
    )


def test_load_all_returns_every_record(tmp_path: Path, valid_record_data: dict[str, Any]) -> None:
    """load_all() returns every record in the dataset."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    records = loader.load_all()

    assert {r.id for r in records} == {"email-001", "email-002", "email-003"}


def test_load_all_caches_result() -> None:
    """A second load_all() call does not hit the repository again."""
    repository = MagicMock(spec=GoldenDatasetRepository)
    repository.get_all.return_value = []
    loader = GoldenDatasetLoader(repository)

    loader.load_all()
    loader.load_all()

    repository.get_all.assert_called_once()


def test_load_all_propagates_not_found() -> None:
    """DatasetNotFoundError from the repository is not swallowed."""
    repository = MagicMock(spec=GoldenDatasetRepository)
    repository.get_all.side_effect = DatasetNotFoundError("no dataset files")
    loader = GoldenDatasetLoader(repository)

    with pytest.raises(DatasetNotFoundError):
        loader.load_all()


def test_get_by_id_caches_result() -> None:
    """A second get_by_id() call for the same id does not hit the repository again."""
    repository = MagicMock(spec=GoldenDatasetRepository)
    repository.get_by_id.return_value = MagicMock()
    loader = GoldenDatasetLoader(repository)

    loader.get_by_id("email-001")
    loader.get_by_id("email-001")

    repository.get_by_id.assert_called_once_with("email-001")


def test_get_by_id_propagates_not_found() -> None:
    """DatasetNotFoundError from the repository is not swallowed."""
    repository = MagicMock(spec=GoldenDatasetRepository)
    repository.get_by_id.side_effect = DatasetNotFoundError("no such record")
    loader = GoldenDatasetLoader(repository)

    with pytest.raises(DatasetNotFoundError):
        loader.get_by_id("email-999")


def test_filter_by_tag_returns_matching_records(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """filter_by_tag() returns only records carrying the given tag."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    matches = loader.filter_by_tag("billing")

    assert {r.id for r in matches} == {"email-001", "email-003"}


def test_filter_by_tag_returns_empty_for_unknown_tag(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """filter_by_tag() returns an empty list when no record carries the tag."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    assert loader.filter_by_tag("nonexistent-tag") == []


def test_filter_by_difficulty_returns_matching_records(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """filter_by_difficulty() returns only records at the given difficulty."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    matches = loader.filter_by_difficulty("hard")

    assert [r.id for r in matches] == ["email-002"]


def test_sample_returns_requested_count(tmp_path: Path, valid_record_data: dict[str, Any]) -> None:
    """sample() returns exactly n distinct records."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    sampled = loader.sample(2, seed=1)

    assert len(sampled) == 2
    assert len({r.id for r in sampled}) == 2


def test_sample_is_deterministic_with_same_seed(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """The same seed produces the same sample."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    first = loader.sample(2, seed=7)
    second = loader.sample(2, seed=7)

    assert [r.id for r in first] == [r.id for r in second]


def test_sample_rejects_negative_n(tmp_path: Path, valid_record_data: dict[str, Any]) -> None:
    """sample() rejects a negative n."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    with pytest.raises(ValueError, match="negative"):
        loader.sample(-1)


def test_sample_rejects_n_larger_than_dataset(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """sample() rejects n larger than the dataset size."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    with pytest.raises(ValueError, match="cannot sample"):
        loader.sample(100)


def test_statistics_reflects_loaded_dataset(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """statistics() computes distributions over the full loaded dataset."""
    _write_sample_dataset(tmp_path, valid_record_data)
    loader = GoldenDatasetLoader(JsonGoldenDatasetRepository(tmp_path))

    stats = loader.statistics()

    assert stats.total_records == 3
    assert stats.duplicate_ids == ()
    assert stats.health_score > 0.0
