"""Shared fixtures and helpers for golden dataset tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture
def valid_record_data() -> dict[str, Any]:
    """Return a minimal, valid set of `EmailRecord` field values."""
    return {
        "id": "email-001",
        "email": "My card was charged twice this month, can you help?",
        "expected_category": "billing",
        "expected_summary": "Customer reports being double-charged.",
        "difficulty": "easy",
        "notes": "",
        "tags": ["duplicate-charge"],
        "created_at": "2026-01-01T00:00:00Z",
        "dataset_version": "v1",
    }


def write_dataset(directory: Path, filename: str, records: list[dict[str, Any]]) -> Path:
    """Write `records` as a dataset JSON file under `directory`.

    Args:
        directory: Destination directory, must already exist.
        filename: File name, e.g. 'v1.json'.
        records: List of record mappings to serialize as a JSON array.

    Returns:
        The path to the written file.
    """
    path = directory / filename
    path.write_text(json.dumps(records), encoding="utf-8")
    return path
