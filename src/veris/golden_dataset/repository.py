"""Abstract golden dataset storage interface — the "port" in clean architecture.

Concrete adapters (JSON files today, potentially a database later) implement
this interface so that application-layer code (`GoldenDatasetLoader`) never
depends on a specific storage technology. This mirrors `veris.prompts.repository`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.golden_dataset.models import EmailRecord


class GoldenDatasetRepository(ABC):
    """Storage-agnostic interface for retrieving golden dataset records."""

    @abstractmethod
    def get_all(self) -> list[EmailRecord]:
        """Return every record in the dataset.

        Returns:
            All `EmailRecord` instances, across all loaded dataset files.

        Raises:
            DatasetNotFoundError: If no dataset files are available.
            DuplicateRecordError: If two records share the same id.
        """

    @abstractmethod
    def get_by_id(self, record_id: str) -> EmailRecord:
        """Return the record with the given id.

        Args:
            record_id: The record identifier to retrieve, e.g. 'email-001'.

        Returns:
            The matching `EmailRecord`.

        Raises:
            DatasetNotFoundError: If no record with that id exists.
        """

    @abstractmethod
    def list_versions(self) -> list[str]:
        """Return all dataset version identifiers present in storage.

        Returns:
            A list of version strings, e.g. `['v1']`.
        """
