"""Process-wide logging configuration."""

from __future__ import annotations

import logging
import logging.config
from typing import Any

from model_regression_system.config import Settings, get_settings

_LOGGER = logging.getLogger(__name__)

_CONSOLE_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_JSON_FORMAT = (
    '{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
    '"logger": "%(name)s", "message": "%(message)s"}'
)


def build_logging_config(settings: Settings) -> dict[str, Any]:
    """Build a `logging.config.dictConfig`-compatible configuration dictionary.

    Args:
        settings: Application settings controlling log level and output format.

    Returns:
        A dictConfig-compatible configuration dictionary.
    """
    formatter = "json" if settings.log_format == "json" else "console"
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "console": {"format": _CONSOLE_FORMAT},
            "json": {"format": _JSON_FORMAT},
        },
        "handlers": {
            "default": {
                "class": "logging.StreamHandler",
                "formatter": formatter,
                "stream": "ext://sys.stdout",
            },
        },
        "root": {
            "level": settings.log_level,
            "handlers": ["default"],
        },
    }


def configure_logging(settings: Settings | None = None) -> None:
    """Configure process-wide logging from application settings.

    Args:
        settings: Optional settings override. Defaults to the cached global
            settings when not provided.

    Raises:
        ValueError: If the generated logging configuration is invalid.
    """
    resolved_settings = settings if settings is not None else get_settings()
    config = build_logging_config(resolved_settings)
    try:
        logging.config.dictConfig(config)
    except (ValueError, TypeError):
        logging.basicConfig(level=logging.INFO)
        _LOGGER.exception("Failed to apply logging configuration, falling back to basicConfig")
        raise
    _LOGGER.debug(
        "Logging configured with level=%s format=%s",
        resolved_settings.log_level,
        resolved_settings.log_format,
    )
