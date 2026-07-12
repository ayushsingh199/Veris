"""Shared SQLAlchemy declarative base and schema version constants.

`SCHEMA_VERSION` describes the shape of the tables themselves;
`MIGRATION_VERSION` tracks which data migration has been applied against
that shape. Neither is enforced by a migration framework yet — see Part D
of the Phase 7 spec and the README's "Schema versioning" section for why
that's a deliberate, documented gap rather than an oversight.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

SCHEMA_VERSION = 1
MIGRATION_VERSION = 1


class Base(DeclarativeBase):
    """Declarative base class for every Veris ORM model."""


class TZDateTime(TypeDecorator[datetime]):
    """Stores timezone-aware datetimes as naive UTC; restores UTC tzinfo on read.

    Unlike PostgreSQL, SQLite has no native timezone-aware timestamp type:
    without this conversion, every datetime read back from the database
    would be naive and fail the timezone-aware-timestamp validators every
    Pydantic model in this codebase already enforces.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """Convert an outgoing timezone-aware datetime to naive UTC for storage.

        Args:
            value: The datetime being written, or None.
            dialect: The active SQLAlchemy dialect (unused; behavior is dialect-independent).

        Returns:
            A naive UTC datetime, or None.

        Raises:
            ValueError: If `value` is timezone-naive.
        """
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("TZDateTime requires a timezone-aware datetime")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """Reattach UTC tzinfo to a datetime read back from storage.

        Args:
            value: The naive datetime read from the database, or None.
            dialect: The active SQLAlchemy dialect (unused; behavior is dialect-independent).

        Returns:
            A timezone-aware UTC datetime, or None.
        """
        if value is None:
            return None
        return value.replace(tzinfo=UTC)
