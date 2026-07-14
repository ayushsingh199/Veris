"""Health, readiness, and version schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Liveness: the process is up and serving requests."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ok"] = Field(default="ok", description="Always 'ok' if this responds at all.")


class ReadinessCheck(BaseModel):
    """The outcome of one dependency check performed for readiness."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(..., description="The dependency checked, e.g. 'run_store'.")
    healthy: bool = Field(..., description="Whether this dependency responded successfully.")
    detail: str | None = Field(default=None, description="Failure detail, if unhealthy.")


class ReadyResponse(BaseModel):
    """Readiness: whether this instance can currently serve traffic."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ready", "not_ready"] = Field(..., description="The overall readiness verdict.")
    checks: list[ReadinessCheck] = Field(..., description="Every dependency check performed.")


class VersionResponse(BaseModel):
    """Build/version information for this deployment."""

    model_config = ConfigDict(frozen=True)

    version: str = Field(..., description="The Veris application version.")
    api_version: str = Field(..., description="The API contract version, e.g. 'v1'.")
    environment: str = Field(..., description="The deployment environment name.")
    git_sha: str | None = Field(default=None, description="The git commit this build was cut from.")
    build_timestamp: str | None = Field(
        default=None, description="When this image was built, ISO 8601."
    )
    schema_version: int = Field(..., description="The persisted database schema version.")
    migration_version: int = Field(..., description="The applied migration version.")
