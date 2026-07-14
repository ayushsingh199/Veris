"""Centralized API error handling (Part H): typed exceptions + registered handlers."""

from __future__ import annotations

from veris.api.exceptions.api_exceptions import (
    APIError,
    ConflictAPIError,
    NotFoundAPIError,
    ServiceUnavailableAPIError,
)
from veris.api.exceptions.handlers import register_exception_handlers

__all__ = [
    "APIError",
    "ConflictAPIError",
    "NotFoundAPIError",
    "ServiceUnavailableAPIError",
    "register_exception_handlers",
]
