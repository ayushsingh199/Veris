"""ORM tables for persisted regression comparisons: comparisons, rule_results.

`baseline_run_id` / `candidate_run_id` are plain indexed columns, not
foreign keys — a comparison is a standalone audit record that should stay
queryable even if one of the runs it referenced is later deleted via
`RunStore.delete_run()`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from veris.storage.orm.base import Base, TZDateTime


class ComparisonRow(Base):
    """One persisted `RegressionResult` (comparison + summary, minus rule results)."""

    __tablename__ = "comparisons"

    comparison_id: Mapped[str] = mapped_column(String, primary_key=True)
    baseline_run_id: Mapped[str] = mapped_column(String, index=True)
    candidate_run_id: Mapped[str] = mapped_column(String, index=True)
    task_name: Mapped[str] = mapped_column(String, index=True)
    overall_severity: Mapped[str] = mapped_column(String, index=True)
    overall_regression_score: Mapped[float] = mapped_column(Float)
    rules_passed: Mapped[int] = mapped_column(Integer)
    rules_failed: Mapped[int] = mapped_column(Integer)
    compared_at: Mapped[datetime] = mapped_column(TZDateTime, index=True)
    metric_deltas: Mapped[dict[str, Any]] = mapped_column(JSON)
    new_failures: Mapped[list[str]] = mapped_column(JSON)
    resolved_failures: Mapped[list[str]] = mapped_column(JSON)
    unchanged_failures: Mapped[list[str]] = mapped_column(JSON)
    prediction_deltas: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    comparison_dir: Mapped[str] = mapped_column(String)
    files: Mapped[dict[str, str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TZDateTime)

    rule_results: Mapped[list[RuleResultRow]] = relationship(
        back_populates="comparison", cascade="all, delete-orphan"
    )


class RuleResultRow(Base):
    """One `RuleResult` belonging to a persisted comparison."""

    __tablename__ = "rule_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    comparison_id: Mapped[str] = mapped_column(ForeignKey("comparisons.comparison_id"), index=True)
    rule_name: Mapped[str] = mapped_column(String, index=True)
    severity: Mapped[str] = mapped_column(String, index=True)
    passed: Mapped[bool] = mapped_column(Boolean)
    message: Mapped[str] = mapped_column(String)
    details: Mapped[dict[str, Any]] = mapped_column(JSON)

    comparison: Mapped[ComparisonRow] = relationship(back_populates="rule_results")
