"""Cross-record, collection-level validation for the golden dataset.

`EmailRecord` enforces per-field rules via Pydantic. This module enforces
invariants that only make sense across a collection of records: id
uniqueness and filename/version consistency. Mirrors `veris.prompts.validator`.
"""

from __future__ import annotations

import logging
from pathlib import Path

from veris.golden_dataset.exceptions import DatasetValidationError, DuplicateRecordError
from veris.golden_dataset.models import EmailRecord

_LOGGER = logging.getLogger(__name__)


class GoldenDatasetValidator:
    """Validates invariants spanning multiple golden dataset records."""

    def validate_unique_ids(self, records: list[EmailRecord]) -> None:
        """Ensure no two records share the same id.

        Args:
            records: All records currently known to a repository.

        Raises:
            DuplicateRecordError: If any id appears more than once.
        """
        seen: set[str] = set()
        duplicates: set[str] = set()
        for record in records:
            if record.id in seen:
                duplicates.add(record.id)
            seen.add(record.id)

        if duplicates:
            _LOGGER.error("Duplicate golden dataset record ids detected: %s", sorted(duplicates))
            raise DuplicateRecordError(f"Duplicate record id(s) found: {sorted(duplicates)}")

    def validate_filename_matches_version(self, path: Path, records: list[EmailRecord]) -> None:
        """Ensure a dataset file's name matches the version its records declare.

        Args:
            path: Path to the JSON file that produced `records`.
            records: The parsed records loaded from `path`.

        Raises:
            DatasetValidationError: If the records in `path` declare more
                than one distinct `dataset_version`, or the filename stem
                does not equal that version.
        """
        if not records:
            return

        versions = {record.dataset_version for record in records}
        if len(versions) > 1:
            _LOGGER.error("Mixed dataset_version values in %s: %s", path, sorted(versions))
            raise DatasetValidationError(
                f"{path.name} contains mixed dataset_version values: {sorted(versions)}"
            )

        (version,) = versions
        if path.stem != version:
            _LOGGER.error(
                "Filename/version mismatch: file=%s declared_version=%s", path.name, version
            )
            raise DatasetValidationError(
                f"File {path.name!r} declares dataset_version {version!r}; "
                f"expected the file to be named '{version}.json'"
            )
