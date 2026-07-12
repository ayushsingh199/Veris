"""Tests for JsonGoldenDatasetRepository."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.golden_dataset.conftest import write_dataset
from veris.golden_dataset.exceptions import (
    DatasetNotFoundError,
    DatasetParsingError,
    DatasetValidationError,
    DuplicateRecordError,
)
from veris.golden_dataset.json_repository import JsonGoldenDatasetRepository


def _record(record_id: str, valid_record_data: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    data = dict(valid_record_data)
    data["id"] = record_id
    data.update(overrides)
    return data


def test_get_all_returns_every_record(tmp_path: Path, valid_record_data: dict[str, Any]) -> None:
    """get_all() returns every record across dataset files."""
    write_dataset(
        tmp_path,
        "v1.json",
        [_record("email-001", valid_record_data), _record("email-002", valid_record_data)],
    )
    repository = JsonGoldenDatasetRepository(tmp_path)

    records = repository.get_all()

    assert {r.id for r in records} == {"email-001", "email-002"}


def test_get_by_id_returns_matching_record(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """get_by_id() returns the record whose id matches the request."""
    write_dataset(
        tmp_path,
        "v1.json",
        [_record("email-001", valid_record_data), _record("email-002", valid_record_data)],
    )
    repository = JsonGoldenDatasetRepository(tmp_path)

    record = repository.get_by_id("email-002")

    assert record.id == "email-002"


def test_get_by_id_raises_not_found_for_missing_id(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """get_by_id() raises DatasetNotFoundError for an unknown id."""
    write_dataset(tmp_path, "v1.json", [_record("email-001", valid_record_data)])
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DatasetNotFoundError, match="email-999"):
        repository.get_by_id("email-999")


def test_missing_directory_raises_not_found(tmp_path: Path) -> None:
    """Operations against a non-existent directory raise DatasetNotFoundError."""
    repository = JsonGoldenDatasetRepository(tmp_path / "does-not-exist")

    with pytest.raises(DatasetNotFoundError):
        repository.get_all()


def test_empty_directory_raises_not_found(tmp_path: Path) -> None:
    """An existing but empty directory raises DatasetNotFoundError."""
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DatasetNotFoundError):
        repository.get_all()


def test_list_versions_returns_sorted_versions(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """list_versions() returns all distinct versions in numeric order."""
    write_dataset(tmp_path, "v1.json", [_record("email-001", valid_record_data)])
    v2_record = _record(
        "email-002", valid_record_data, dataset_version="v2", created_at="2026-06-01T00:00:00Z"
    )
    write_dataset(tmp_path, "v2.json", [v2_record])
    repository = JsonGoldenDatasetRepository(tmp_path)

    assert repository.list_versions() == ["v1", "v2"]


def test_bad_json_raises_parsing_error(tmp_path: Path) -> None:
    """Malformed JSON content raises DatasetParsingError."""
    path = tmp_path / "v1.json"
    path.write_text("[{not valid json", encoding="utf-8")
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DatasetParsingError):
        repository.get_all()


def test_non_array_json_raises_parsing_error(tmp_path: Path) -> None:
    """A JSON file whose top level is not an array raises DatasetParsingError."""
    path = tmp_path / "v1.json"
    path.write_text('{"not": "an array"}', encoding="utf-8")
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DatasetParsingError):
        repository.get_all()


def test_missing_required_field_raises_validation_error(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """A record missing a required field raises DatasetValidationError."""
    incomplete = dict(valid_record_data)
    del incomplete["expected_summary"]
    write_dataset(tmp_path, "v1.json", [incomplete])
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DatasetValidationError):
        repository.get_all()


def test_filename_version_mismatch_raises_validation_error(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """A file named 'v2.json' with records declaring 'v1' fails filename validation."""
    write_dataset(tmp_path, "v2.json", [_record("email-001", valid_record_data)])
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DatasetValidationError):
        repository.get_all()


def test_duplicate_ids_raise_duplicate_record_error(
    tmp_path: Path, valid_record_data: dict[str, Any]
) -> None:
    """Two records sharing the same id raise DuplicateRecordError."""
    write_dataset(
        tmp_path,
        "v1.json",
        [_record("email-001", valid_record_data), _record("email-001", valid_record_data)],
    )
    repository = JsonGoldenDatasetRepository(tmp_path)

    with pytest.raises(DuplicateRecordError):
        repository.get_all()
