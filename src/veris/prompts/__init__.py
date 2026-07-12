"""Prompt versioning system: load, validate, and cache versioned prompt configs."""

from __future__ import annotations

from pathlib import Path

from veris.prompts.exceptions import (
    DuplicateVersionError,
    PromptError,
    PromptNotFoundError,
    PromptParsingError,
    PromptValidationError,
)
from veris.prompts.loader import PromptLoader
from veris.prompts.models import FewShotExample, PromptConfig
from veris.prompts.repository import PromptRepository
from veris.prompts.validator import PromptValidator
from veris.prompts.yaml_repository import YamlPromptRepository

__all__ = [
    "DuplicateVersionError",
    "FewShotExample",
    "PromptConfig",
    "PromptError",
    "PromptLoader",
    "PromptNotFoundError",
    "PromptParsingError",
    "PromptRepository",
    "PromptValidationError",
    "PromptValidator",
    "YamlPromptRepository",
    "create_default_prompt_loader",
]

_DEFAULT_PROMPTS_DIR = Path("prompts")


def create_default_prompt_loader(prompts_dir: str | Path = _DEFAULT_PROMPTS_DIR) -> PromptLoader:
    """Compose a `PromptLoader` backed by the default YAML repository.

    This is the composition root for the common case; it wires a concrete
    `YamlPromptRepository` into a storage-agnostic `PromptLoader`.

    Args:
        prompts_dir: Directory containing versioned prompt YAML files.
            Defaults to `prompts/` relative to the current working directory.

    Returns:
        A ready-to-use `PromptLoader`.
    """
    repository = YamlPromptRepository(prompts_dir)
    return PromptLoader(repository)
