"""JSON-file-backed implementation of the golden dataset repository port."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from pydantic import ValidationError

from veris.golden_dataset.exceptions import (
    DatasetNotFoundError,
    DatasetParsingError,
    DatasetValidationError,
)
from veris.golden_dataset.models import EmailRecord
from veris.golden_dataset.repository import GoldenDatasetRepository
from veris.golden_dataset.validator import GoldenDatasetValidator

_LOGGER = logging.getLogger(__name__)


def _version_sort_key(version: str) -> int:
    """Extract the numeric ordinal from a `vN`-style version string.

    Args:
        version: A version identifier already validated as `vN`.

    Returns:
        The integer `N`, used to sort versions numerically (`v2` < `v10`).
    """
    return int(version.removeprefix("v"))


class JsonGoldenDatasetRepository(GoldenDatasetRepository):
    """Loads and validates `EmailRecord` objects from a directory of JSON files.

    Each file is a JSON array of records sharing one `dataset_version`
    (e.g. `v1.json`). Mirrors `veris.prompts.yaml_repository.YamlPromptRepository`.
    """

    def __init__(
        self, dataset_dir: str | Path, validator: GoldenDatasetValidator | None = None
    ) -> None:
        """Initialize the repository.

        Args:
            dataset_dir: Directory containing one JSON file per dataset version.
            validator: Cross-file validator. Defaults to a new `GoldenDatasetValidator`.
        """
        self._dataset_dir = Path(dataset_dir)
        self._validator = validator or GoldenDatasetValidator()

    def get_all(self) -> list[EmailRecord]:
        """Return every record in the dataset.

        Returns:
            All `EmailRecord` instances, across all loaded dataset files.

        Raises:
            DatasetNotFoundError: If no dataset files are available.
            DuplicateRecordError: If two records share the same id.
        """
        return self._load_all()

    def get_by_id(self, record_id: str) -> EmailRecord:
        """Return the record with the given id.

        Args:
            record_id: The record identifier to retrieve, e.g. 'email-001'.

        Returns:
            The matching `EmailRecord`.

        Raises:
            DatasetNotFoundError: If no record with that id exists.
        """
        for record in self._load_all():
            if record.id == record_id:
                return record
        _LOGGER.error("Golden dataset record not found: id=%s", record_id)
        raise DatasetNotFoundError(f"No record with id {record_id!r} in {self._dataset_dir}")

    def list_versions(self) -> list[str]:
        """Return all dataset version identifiers present in storage.

        Returns:
            A sorted list of version strings, e.g. `['v1']`.

        Raises:
            DatasetNotFoundError: If no dataset files are available.
        """
        records = self._load_all()
        return sorted({record.dataset_version for record in records}, key=_version_sort_key)

    def _load_all(self) -> list[EmailRecord]:
        """Load and cross-validate every record across all dataset files.

        Returns:
            All parsed `EmailRecord` instances.

        Raises:
            DatasetNotFoundError: If no dataset files exist.
            DuplicateRecordError: If two records share the same id.
        """
        records: list[EmailRecord] = []
        for path in self._iter_dataset_files():
            records.extend(self._load_file(path))
        if not records:
            raise DatasetNotFoundError(f"No dataset files found in {self._dataset_dir}")
        self._validator.validate_unique_ids(records)
        return records

    def _iter_dataset_files(self) -> list[Path]:
        """List all JSON dataset files in the configured directory.

        Returns:
            A sorted list of file paths with a `.json` suffix.

        Raises:
            DatasetNotFoundError: If the dataset directory does not exist.
        """
        if not self._dataset_dir.is_dir():
            _LOGGER.error("Dataset directory does not exist: %s", self._dataset_dir)
            raise DatasetNotFoundError(f"Dataset directory does not exist: {self._dataset_dir}")
        return sorted(
            path
            for path in self._dataset_dir.iterdir()
            if path.is_file() and path.suffix == ".json"
        )

    def _load_file(self, path: Path) -> list[EmailRecord]:
        """Parse and validate every record in a single dataset JSON file.

        Args:
            path: Path to the JSON file to load.

        Returns:
            The validated `EmailRecord` list from `path`.

        Raises:
            DatasetParsingError: If the file is not valid JSON, or is not
                a JSON array.
            DatasetValidationError: If any record fails field validation,
                or the filename does not match the declared version.
        """
        _LOGGER.info("Loading dataset file: %s", path)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            _LOGGER.error("Failed to parse JSON: %s (%s)", path, exc)
            raise DatasetParsingError(f"Invalid JSON in {path}: {exc}") from exc

        if not isinstance(raw, list):
            _LOGGER.error("Dataset file did not contain a JSON array: %s", path)
            raise DatasetParsingError(f"Dataset file {path} must contain a JSON array")

        records: list[EmailRecord] = []
        for index, item in enumerate(raw):
            try:
                records.append(EmailRecord.model_validate(item))
            except ValidationError as exc:
                _LOGGER.error("Record validation failed at index %d in %s: %s", index, path, exc)
                raise DatasetValidationError(
                    f"Invalid record at index {index} in {path}: {exc}"
                ) from exc

        self._validator.validate_filename_matches_version(path, records)
        _LOGGER.info("Loaded %d records from %s", len(records), path)
        return records
