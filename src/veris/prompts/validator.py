"""Cross-file, collection-level validation for prompt configurations.

`PromptConfig` enforces per-field rules via Pydantic. This module enforces
invariants that only make sense across a collection of prompt files, such
as version uniqueness and filename/version consistency.
"""

from __future__ import annotations

import logging
from pathlib import Path

from veris.prompts.exceptions import DuplicateVersionError, PromptValidationError
from veris.prompts.models import PromptConfig

_LOGGER = logging.getLogger(__name__)


class PromptValidator:
    """Validates invariants spanning multiple prompt configurations."""

    def validate_unique_versions(self, configs: list[PromptConfig]) -> None:
        """Ensure no two prompt configs declare the same version.

        Args:
            configs: All prompt configurations currently known to a repository.

        Raises:
            DuplicateVersionError: If any version identifier appears more than once.
        """
        seen: set[str] = set()
        duplicates: set[str] = set()
        for config in configs:
            if config.version in seen:
                duplicates.add(config.version)
            seen.add(config.version)

        if duplicates:
            _LOGGER.error("Duplicate prompt versions detected: %s", sorted(duplicates))
            raise DuplicateVersionError(f"Duplicate prompt version(s) found: {sorted(duplicates)}")

    def validate_filename_matches_version(self, path: Path, config: PromptConfig) -> None:
        """Ensure a prompt file's name matches its declared version field.

        Args:
            path: Path to the YAML file that produced `config`.
            config: The parsed prompt configuration.

        Raises:
            PromptValidationError: If the filename stem does not equal the version.
        """
        if path.stem != config.version:
            _LOGGER.error(
                "Filename/version mismatch: file=%s declared_version=%s",
                path.name,
                config.version,
            )
            raise PromptValidationError(
                f"File {path.name!r} declares version {config.version!r}; "
                f"expected the file to be named '{config.version}.yaml' (or .yml)"
            )
