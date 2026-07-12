"""Artifact persistence: the `ArtifactRepository` port and its filesystem adapter.

Part D requires real artifacts on disk today; Part G requires the storage
abstraction to be swappable later (e.g. S3) without touching the runner.
`FileSystemArtifactRepository` is today's concrete implementation of the
`ArtifactRepository` port.
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path

from veris.evaluation.exceptions import ArtifactNotFoundError
from veris.evaluation.results import ArtifactManifest, EvaluationResult

_LOGGER = logging.getLogger(__name__)
_MANIFEST_FILENAME = "manifest.json"


class ArtifactRepository(ABC):
    """Storage-agnostic interface for persisting and retrieving run artifacts."""

    @abstractmethod
    def save(self, result: EvaluationResult) -> ArtifactManifest:
        """Persist an evaluation run's artifacts.

        Args:
            result: The completed evaluation result to persist.

        Returns:
            A manifest describing what was written and where.
        """

    @abstractmethod
    def load_manifest(self, run_id: str) -> ArtifactManifest:
        """Load a previously saved run's artifact manifest.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The `ArtifactManifest` for that run.

        Raises:
            ArtifactNotFoundError: If no artifacts exist for `run_id`.
        """


class FileSystemArtifactRepository(ArtifactRepository):
    """Writes evaluation artifacts to `<base_dir>/<run_id>/` as JSON/text files."""

    def __init__(self, base_dir: str | Path = "artifacts") -> None:
        """Initialize the repository.

        Args:
            base_dir: Root directory under which each run gets its own subdirectory.
        """
        self._base_dir = Path(base_dir)

    def save(self, result: EvaluationResult) -> ArtifactManifest:
        """Write predictions.json, metrics.json, summary.json, metadata.json, and logs.txt.

        Args:
            result: The completed evaluation result to persist.

        Returns:
            A manifest describing the written files.

        Raises:
            OSError: If the artifact directory cannot be created or written to.
        """
        run_dir = self._base_dir / result.run_id
        try:
            run_dir.mkdir(parents=True, exist_ok=True)
            _write_json(
                run_dir / "predictions.json",
                [p.model_dump(mode="json") for p in result.predictions],
            )
            _write_json(
                run_dir / "metrics.json",
                [m.model_dump(mode="json") for m in result.summary.metrics],
            )
            _write_json(run_dir / "summary.json", result.summary.model_dump(mode="json"))
            _write_json(run_dir / "metadata.json", result.task.model_dump(mode="json"))
            (run_dir / "logs.txt").write_text("\n".join(result.log_lines) + "\n", encoding="utf-8")
        except OSError:
            _LOGGER.exception("Failed to write artifacts for run_id=%s", result.run_id)
            raise

        manifest = ArtifactManifest(
            run_id=result.run_id,
            artifact_dir=str(run_dir),
            files={
                "predictions": "predictions.json",
                "metrics": "metrics.json",
                "summary": "summary.json",
                "metadata": "metadata.json",
                "logs": "logs.txt",
            },
            created_at=datetime.now(UTC),
        )
        _write_json(run_dir / _MANIFEST_FILENAME, manifest.model_dump(mode="json"))
        _LOGGER.info("Saved artifacts for run_id=%s at %s", result.run_id, run_dir)
        return manifest

    def load_manifest(self, run_id: str) -> ArtifactManifest:
        """Load a previously saved run's artifact manifest from disk.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The `ArtifactManifest` for that run.

        Raises:
            ArtifactNotFoundError: If no manifest exists for `run_id`.
        """
        manifest_path = self._base_dir / run_id / _MANIFEST_FILENAME
        if not manifest_path.is_file():
            _LOGGER.error("No artifacts found for run_id=%s", run_id)
            raise ArtifactNotFoundError(f"No artifact manifest found for run {run_id!r}")
        return ArtifactManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: object) -> None:
    """Write `data` as pretty-printed JSON to `path`.

    Args:
        path: Destination file path.
        data: JSON-serializable data to write.
    """
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
