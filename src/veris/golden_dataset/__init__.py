"""Golden dataset system: hand-authored, ground-truth email classification records."""

from __future__ import annotations

from pathlib import Path

from veris.golden_dataset.exceptions import (
    DatasetError,
    DatasetNotFoundError,
    DatasetParsingError,
    DatasetValidationError,
    DuplicateRecordError,
)
from veris.golden_dataset.json_repository import JsonGoldenDatasetRepository
from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.golden_dataset.models import Difficulty, EmailRecord
from veris.golden_dataset.repository import GoldenDatasetRepository
from veris.golden_dataset.statistics import DatasetStatistics, compute_statistics
from veris.golden_dataset.validator import GoldenDatasetValidator

__all__ = [
    "DatasetError",
    "DatasetNotFoundError",
    "DatasetParsingError",
    "DatasetStatistics",
    "DatasetValidationError",
    "Difficulty",
    "DuplicateRecordError",
    "EmailRecord",
    "GoldenDatasetLoader",
    "GoldenDatasetRepository",
    "GoldenDatasetValidator",
    "JsonGoldenDatasetRepository",
    "compute_statistics",
    "create_default_dataset_loader",
]

_DEFAULT_DATASET_DIR = Path("golden_dataset")


def create_default_dataset_loader(
    dataset_dir: str | Path = _DEFAULT_DATASET_DIR,
) -> GoldenDatasetLoader:
    """Compose a `GoldenDatasetLoader` backed by the default JSON repository.

    Args:
        dataset_dir: Directory containing versioned dataset JSON files.
            Defaults to `golden_dataset/` relative to the current working directory.

    Returns:
        A ready-to-use `GoldenDatasetLoader`.
    """
    repository = JsonGoldenDatasetRepository(dataset_dir)
    return GoldenDatasetLoader(repository)
