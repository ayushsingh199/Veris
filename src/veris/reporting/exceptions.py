"""Typed exceptions for the reporting layer."""

from __future__ import annotations


class ReportingError(Exception):
    """Base class for all reporting layer errors."""


class UnsupportedExportFormatError(ReportingError):
    """Raised when `export_report()` is asked for an unregistered format name."""
