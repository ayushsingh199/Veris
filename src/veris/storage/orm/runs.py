"""ORM tables for a single persisted run: runs, tasks, metrics, predictions,
artifacts, run_tags.

`model`/`provider`/`prompt_version`/`dataset_version` live on `RunRow`
itself (not only on `TaskRow`) so the common Part E queries (by provider,
by prompt version, ...) never require a join — the same denormalization
`RunMetadata` already uses in `veris.regression.models`. They are nullable
because `SQLiteRunRepository` (a Part H legacy adapter) can persist a bare
`EvaluationSummary`, which carries none of that task-level detail.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from veris.storage.orm.base import Base, TZDateTime


class RunRow(Base):
    """One evaluation run's identity, timing, and denormalized query columns."""

    __tablename__ = "runs"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    task_name: Mapped[str] = mapped_column(String, index=True)
    model: Mapped[str | None] = mapped_column(String, index=True, default=None)
    provider: Mapped[str | None] = mapped_column(String, index=True, default=None)
    prompt_version: Mapped[str | None] = mapped_column(String, index=True, default=None)
    dataset_version: Mapped[str | None] = mapped_column(String, index=True, default=None)
    total_records: Mapped[int] = mapped_column(Integer)
    successful_predictions: Mapped[int] = mapped_column(Integer)
    failed_predictions: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(TZDateTime, index=True)
    completed_at: Mapped[datetime] = mapped_column(TZDateTime)
    duration_seconds: Mapped[float] = mapped_column(Float)
    schema_version: Mapped[int] = mapped_column(Integer)
    migration_version: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TZDateTime)
    updated_at: Mapped[datetime] = mapped_column(TZDateTime)

    task: Mapped[TaskRow | None] = relationship(
        back_populates="run", uselist=False, cascade="all, delete-orphan"
    )
    metrics: Mapped[list[MetricRow]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    predictions: Mapped[list[PredictionRow]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    artifact: Mapped[ArtifactRow | None] = relationship(
        back_populates="run", uselist=False, cascade="all, delete-orphan"
    )
    tags: Mapped[list[RunTagRow]] = relationship(back_populates="run", cascade="all, delete-orphan")


class TaskRow(Base):
    """The parts of `EvaluationTask` not already denormalized onto `RunRow`."""

    __tablename__ = "tasks"

    run_id: Mapped[str] = mapped_column(ForeignKey("runs.run_id"), primary_key=True)
    description: Mapped[str] = mapped_column(String)
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON)
    metrics_requested: Mapped[list[str]] = mapped_column(JSON)

    run: Mapped[RunRow] = relationship(back_populates="task")


class MetricRow(Base):
    """One computed `MetricResult` belonging to a run."""

    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.run_id"), index=True)
    metric_name: Mapped[str] = mapped_column(String, index=True)
    value: Mapped[float] = mapped_column(Float)
    details: Mapped[dict[str, Any]] = mapped_column(JSON)

    run: Mapped[RunRow] = relationship(back_populates="metrics")


class PredictionRow(Base):
    """One `PredictionRecord` belonging to a run."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.run_id"), index=True)
    record_id: Mapped[str] = mapped_column(String, index=True)
    input: Mapped[dict[str, Any]] = mapped_column(JSON)
    expected_output: Mapped[dict[str, Any]] = mapped_column(JSON)
    actual_output: Mapped[dict[str, Any] | None] = mapped_column(JSON, default=None)
    error: Mapped[str | None] = mapped_column(String, default=None)
    latency_ms: Mapped[float | None] = mapped_column(Float, default=None)
    input_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    output_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    total_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    estimated_cost: Mapped[float | None] = mapped_column(Float, default=None)
    timestamp: Mapped[datetime] = mapped_column(TZDateTime)

    run: Mapped[RunRow] = relationship(back_populates="predictions")


class ArtifactRow(Base):
    """The non-tabular parts of a run's artifacts: file manifest and log lines."""

    __tablename__ = "artifacts"

    run_id: Mapped[str] = mapped_column(ForeignKey("runs.run_id"), primary_key=True)
    artifact_dir: Mapped[str] = mapped_column(String)
    files: Mapped[dict[str, str]] = mapped_column(JSON)
    log_lines: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TZDateTime)

    run: Mapped[RunRow] = relationship(back_populates="artifact")


class RunTagRow(Base):
    """One tag assigned to a run. A run may carry many tags."""

    __tablename__ = "run_tags"
    __table_args__ = (UniqueConstraint("run_id", "tag", name="uq_run_tags_run_id_tag"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.run_id"), index=True)
    tag: Mapped[str] = mapped_column(String, index=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime)

    run: Mapped[RunRow] = relationship(back_populates="tags")
