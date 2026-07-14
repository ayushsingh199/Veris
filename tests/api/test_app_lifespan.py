"""Tests for `create_app`'s lifespan (Phase 12 Part B: graceful shutdown)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from veris.api.app import create_app
from veris.api.config import APISettings
from veris.storage.sqlite import SQLiteRunStore


def test_lifespan_disposes_the_run_stores_database_on_shutdown(tmp_path: Path) -> None:
    """Exiting the app's lifespan disposes the SQLiteRunStore's Database engine."""
    app = create_app(APISettings(database_url=f"sqlite:///{tmp_path / 'veris.db'}"))
    run_store = app.state.run_store
    assert isinstance(run_store, SQLiteRunStore)

    with patch.object(run_store.database, "dispose") as mock_dispose:
        with TestClient(app) as client:
            assert client.get("/api/v1/health").status_code == 200
            mock_dispose.assert_not_called()
        mock_dispose.assert_called_once()
