"""YAML-file-backed implementation of the prompt repository port."""

from __future__ import annotations

import logging
from pathlib import Path

import yaml
from pydantic import ValidationError

from veris.prompts.exceptions import (
    PromptNotFoundError,
    PromptParsingError,
    PromptValidationError,
)
from veris.prompts.models import PromptConfig
from veris.prompts.repository import PromptRepository
from veris.prompts.validator import PromptValidator

_LOGGER = logging.getLogger(__name__)
_YAML_SUFFIXES = (".yaml", ".yml")


def _version_sort_key(version: str) -> int:
    """Extract the numeric ordinal from a `vN`-style version string.

    Args:
        version: A version identifier already validated as `vN`.

    Returns:
        The integer `N`, used to sort versions numerically (`v2` < `v10`).
    """
    return int(version.removeprefix("v"))


class YamlPromptRepository(PromptRepository):
    """Loads and validates `PromptConfig` objects from a directory of YAML files.

    Each file is parsed and validated independently, and the full set is
    checked for cross-file invariants (e.g. duplicate versions) via an
    injected `PromptValidator`.
    """

    def __init__(self, prompts_dir: str | Path, validator: PromptValidator | None = None) -> None:
        """Initialize the repository.

        Args:
            prompts_dir: Directory containing one YAML file per prompt version.
            validator: Cross-file validator. Defaults to a new `PromptValidator`.
        """
        self._prompts_dir = Path(prompts_dir)
        self._validator = validator or PromptValidator()

    def get(self, version: str) -> PromptConfig:
        """Return the prompt configuration for an exact version.

        Args:
            version: The version identifier to retrieve, e.g. 'v1'.

        Returns:
            The matching `PromptConfig`.

        Raises:
            PromptNotFoundError: If no prompt with that version exists.
        """
        for path in self._iter_prompt_files():
            config = self._load_file(path)
            if config.version == version:
                return config
        _LOGGER.error("Prompt version not found: %s", version)
        raise PromptNotFoundError(f"No prompt found for version {version!r} in {self._prompts_dir}")

    def get_latest(self) -> PromptConfig:
        """Return the most recently created prompt configuration.

        Returns:
            The `PromptConfig` with the greatest `created_at` timestamp.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """
        configs = self._load_all()
        latest = max(configs, key=lambda config: config.created_at)
        _LOGGER.info(
            "Resolved latest prompt: version=%s created_at=%s", latest.version, latest.created_at
        )
        return latest

    def list_versions(self) -> list[str]:
        """Return all available prompt version identifiers, sorted numerically.

        Returns:
            A list of version strings, e.g. `['v1', 'v2']`.

        Raises:
            PromptNotFoundError: If no prompts are available.
        """
        configs = self._load_all()
        return sorted((config.version for config in configs), key=_version_sort_key)

    def _load_all(self) -> list[PromptConfig]:
        """Load and cross-validate every prompt file in the directory.

        Returns:
            All parsed `PromptConfig` instances.

        Raises:
            PromptNotFoundError: If no prompt files exist.
            DuplicateVersionError: If two files declare the same version.
        """
        configs = [self._load_file(path) for path in self._iter_prompt_files()]
        if not configs:
            raise PromptNotFoundError(f"No prompt files found in {self._prompts_dir}")
        self._validator.validate_unique_versions(configs)
        return configs

    def _iter_prompt_files(self) -> list[Path]:
        """List all YAML prompt files in the configured directory.

        Returns:
            A sorted list of file paths with `.yaml` or `.yml` suffixes.

        Raises:
            PromptNotFoundError: If the prompts directory does not exist.
        """
        if not self._prompts_dir.is_dir():
            _LOGGER.error("Prompts directory does not exist: %s", self._prompts_dir)
            raise PromptNotFoundError(f"Prompts directory does not exist: {self._prompts_dir}")
        return sorted(
            path
            for path in self._prompts_dir.iterdir()
            if path.is_file() and path.suffix in _YAML_SUFFIXES
        )

    def _load_file(self, path: Path) -> PromptConfig:
        """Parse and validate a single prompt YAML file.

        Args:
            path: Path to the YAML file to load.

        Returns:
            The validated `PromptConfig`.

        Raises:
            PromptParsingError: If the file is not valid YAML or is not a mapping.
            PromptValidationError: If the parsed content fails field or
                filename/version validation.
        """
        _LOGGER.info("Loading prompt file: %s", path)
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            _LOGGER.error("Failed to parse YAML: %s (%s)", path, exc)
            raise PromptParsingError(f"Invalid YAML in {path}: {exc}") from exc

        if not isinstance(raw, dict):
            _LOGGER.error("Prompt file did not contain a YAML mapping: %s", path)
            raise PromptParsingError(f"Prompt file {path} must contain a YAML mapping")

        try:
            config = PromptConfig.model_validate(raw)
        except ValidationError as exc:
            _LOGGER.error("Prompt validation failed for %s: %s", path, exc)
            raise PromptValidationError(f"Invalid prompt config in {path}: {exc}") from exc

        self._validator.validate_filename_matches_version(path, config)
        _LOGGER.info("Loaded prompt version=%s from %s", config.version, path)
        return config
