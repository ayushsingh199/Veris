"""Domain exceptions for the prompt versioning system."""

from __future__ import annotations


class PromptError(Exception):
    """Base class for all prompt versioning errors."""


class PromptNotFoundError(PromptError):
    """Raised when a requested prompt version, or any prompt, cannot be found."""


class PromptParsingError(PromptError):
    """Raised when a prompt file cannot be parsed as valid YAML."""


class PromptValidationError(PromptError):
    """Raised when a prompt fails structural or cross-file validation."""


class DuplicateVersionError(PromptValidationError):
    """Raised when two or more prompt files declare the same version."""
