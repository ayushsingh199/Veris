"""Storage metadata section: persistence bookkeeping for the reported run.

Only populated when the run's `RunMetadata` came from a backend that
tracks schema/migration versions (currently `SQLiteRunStore`) — the
filesystem-backed Phase 5/6 path leaves these fields unset, so this
section is simply omitted for those runs rather than showing "unknown".
"""

from __future__ import annotations

import logging

from veris.regression.models import RunMetadata
from veris.reporting.formatting import format_datetime
from veris.reporting.view_models.sections import StorageMetadataSection

_LOGGER = logging.getLogger(__name__)


def build_storage_metadata_section(
    run_metadata: RunMetadata | None,
) -> StorageMetadataSection | None:
    """Build the report's storage metadata section.

    Args:
        run_metadata: Lightweight metadata for this run, if available from a store.

    Returns:
        The populated `StorageMetadataSection`, or None if `run_metadata` is
        absent or its backend doesn't track schema/migration versions.
    """
    if run_metadata is None or run_metadata.schema_version is None:
        _LOGGER.debug("No storage bookkeeping data available; skipping storage metadata section")
        return None

    _LOGGER.debug("Built storage metadata section: run_id=%s", run_metadata.run_id)
    return StorageMetadataSection(
        backend="sqlite",
        schema_version=run_metadata.schema_version,
        migration_version=run_metadata.migration_version or 0,
        created_at_display=(
            format_datetime(run_metadata.created_at) if run_metadata.created_at else "unknown"
        ),
        updated_at_display=(
            format_datetime(run_metadata.updated_at) if run_metadata.updated_at else "unknown"
        ),
    )
