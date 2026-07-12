"""Tests for logging configuration."""

from __future__ import annotations

import logging

from model_regression_system.config import Settings
from model_regression_system.logging_config import build_logging_config, configure_logging


def test_build_logging_config_selects_console_formatter() -> None:
    """The console format maps to the `console` formatter."""
    settings = Settings(_env_file=None, log_format="console")

    config = build_logging_config(settings)

    assert config["handlers"]["default"]["formatter"] == "console"


def test_build_logging_config_selects_json_formatter() -> None:
    """The json format maps to the `json` formatter."""
    settings = Settings(_env_file=None, log_format="json")

    config = build_logging_config(settings)

    assert config["handlers"]["default"]["formatter"] == "json"


def test_configure_logging_sets_root_level() -> None:
    """`configure_logging` applies the configured level to the root logger."""
    settings = Settings(_env_file=None, log_level="WARNING")

    configure_logging(settings)

    assert logging.getLogger().level == logging.WARNING
