"""Smoke tests that validate the real, checked-in golden_dataset/ directory."""

from __future__ import annotations

from pathlib import Path

from veris.golden_dataset import create_default_dataset_loader

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DATASET_DIR = _REPO_ROOT / "golden_dataset"


def test_real_dataset_loads_without_error() -> None:
    """The checked-in golden_dataset/ directory contains valid, unique records."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    records = loader.load_all()

    assert len(records) >= 90


def test_real_dataset_has_approximately_100_records() -> None:
    """The dataset is approximately the ~100 records the spec calls for."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    records = loader.load_all()

    assert 90 <= len(records) <= 110


def test_real_dataset_covers_all_four_categories() -> None:
    """Every supported category is represented in the real dataset."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    stats = loader.statistics()

    assert set(stats.category_distribution) == {"billing", "technical", "account", "general"}
    assert all(count > 0 for count in stats.category_distribution.values())


def test_real_dataset_covers_all_difficulty_levels() -> None:
    """All three difficulty levels appear in the real dataset."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    stats = loader.statistics()

    assert set(stats.difficulty_distribution) == {"easy", "medium", "hard"}


def test_real_dataset_covers_expected_edge_case_tags() -> None:
    """The dataset includes records for each required edge-case category."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    required_tag_groups = {
        "short",
        "long",
        "mixed-language",
        "typo",
        "emoji",
        "sarcasm",
        "ambiguous",
        "multi-issue",
    }

    stats = loader.statistics()

    missing = required_tag_groups - set(stats.tag_distribution)
    assert not missing, f"Missing required edge-case tags: {missing}"


def test_real_dataset_has_no_duplicate_ids() -> None:
    """The real dataset has zero duplicate ids."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    stats = loader.statistics()

    assert stats.duplicate_ids == ()


def test_real_dataset_health_score_is_reasonably_high() -> None:
    """The real, curated dataset scores well on the health heuristic."""
    loader = create_default_dataset_loader(_DATASET_DIR)

    stats = loader.statistics()

    assert stats.health_score >= 0.8
