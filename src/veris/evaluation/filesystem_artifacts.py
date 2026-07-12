"""Filesystem-backed implementation of the `ArtifactRepository` port."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.exceptions import ArtifactNotFoundError
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import ArtifactManifest, EvaluationResult, EvaluationSummary

_LOGGER = logging.getLogger(__name__)
_MANIFEST_FILENAME = "manifest.json"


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
        manifest_path = self._run_dir(run_id) / _MANIFEST_FILENAME
        if not manifest_path.is_file():
            _LOGGER.error("No artifacts found for run_id=%s", run_id)
            raise ArtifactNotFoundError(f"No artifact manifest found for run {run_id!r}")
        return ArtifactManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))

    def list_runs(self) -> list[str]:
        """List every run id with a saved manifest under `base_dir`.

        Returns:
            A list of run ids (subdirectory names containing a manifest.json).
        """
        if not self._base_dir.is_dir():
            return []
        return [
            entry.name
            for entry in self._base_dir.iterdir()
            if entry.is_dir() and (entry / _MANIFEST_FILENAME).is_file()
        ]

    def load_task(self, run_id: str) -> EvaluationTask:
        """Load a run's `EvaluationTask` from its `metadata.json`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `EvaluationTask`.

        Raises:
            ArtifactNotFoundError: If no metadata exists for `run_id`.
        """
        path = self._require_file(run_id, "metadata.json")
        return EvaluationTask.model_validate_json(path.read_text(encoding="utf-8"))

    def load_summary(self, run_id: str) -> EvaluationSummary:
        """Load a run's `EvaluationSummary` from its `summary.json`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `EvaluationSummary`.

        Raises:
            ArtifactNotFoundError: If no summary exists for `run_id`.
        """
        path = self._require_file(run_id, "summary.json")
        return EvaluationSummary.model_validate_json(path.read_text(encoding="utf-8"))

    def load_predictions(self, run_id: str) -> list[PredictionRecord]:
        """Load a run's predictions from its `predictions.json`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `PredictionRecord` list.

        Raises:
            ArtifactNotFoundError: If no predictions exist for `run_id`.
        """
        path = self._require_file(run_id, "predictions.json")
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [PredictionRecord.model_validate(item) for item in raw]

    def load_result(self, run_id: str) -> EvaluationResult:
        """Reconstruct a run's full `EvaluationResult` from its artifacts.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The reconstructed `EvaluationResult`, including log lines from `logs.txt`.

        Raises:
            ArtifactNotFoundError: If artifacts are incomplete or missing for `run_id`.
        """
        task = self.load_task(run_id)
        summary = self.load_summary(run_id)
        predictions = self.load_predictions(run_id)
        logs_path = self._require_file(run_id, "logs.txt")
        log_lines = [line for line in logs_path.read_text(encoding="utf-8").splitlines() if line]
        return EvaluationResult(
            run_id=run_id,
            task=task,
            predictions=predictions,
            summary=summary,
            log_lines=log_lines,
        )

    def _run_dir(self, run_id: str) -> Path:
        """Return the directory a run's artifacts are stored in.

        Args:
            run_id: The run identifier.

        Returns:
            The run's artifact directory path (may not exist).
        """
        return self._base_dir / run_id

    def _require_file(self, run_id: str, filename: str) -> Path:
        """Return the path to a run artifact file, raising if it doesn't exist.

        Args:
            run_id: The run identifier.
            filename: The artifact filename within the run's directory.

        Returns:
            The existing file path.

        Raises:
            ArtifactNotFoundError: If the file does not exist.
        """
        path = self._run_dir(run_id) / filename
        if not path.is_file():
            _LOGGER.error("Missing artifact %s for run_id=%s", filename, run_id)
            raise ArtifactNotFoundError(f"No {filename} found for run {run_id!r}")
        return path


def _write_json(path: Path, data: object) -> None:
    """Write `data` as pretty-printed JSON to `path`.

    Args:
        path: Destination file path.
        data: JSON-serializable data to write.
    """
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
