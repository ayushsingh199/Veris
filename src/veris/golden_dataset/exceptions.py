"""Typed exceptions for the golden dataset system."""

from __future__ import annotations


class DatasetError(Exception):
    """Base class for all golden dataset errors."""


class DatasetNotFoundError(DatasetError):
    """Raised when a requested record, or the dataset itself, cannot be found."""


class DatasetParsingError(DatasetError):
    """Raised when a dataset file cannot be parsed as valid JSON."""


class DatasetValidationError(DatasetError):
    """Raised when a dataset fails structural or cross-record validation."""


class DuplicateRecordError(DatasetValidationError):
    """Raised when two or more records in the dataset share the same id."""
