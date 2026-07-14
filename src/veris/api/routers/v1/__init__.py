"""Aggregates every `/api/v1` resource router into one `APIRouter`."""

from __future__ import annotations

from fastapi import APIRouter

from veris.api.routers.v1 import (
    config,
    datasets,
    evaluations,
    health,
    notifications,
    pipeline,
    prompts,
    regressions,
    reports,
    runs,
)

router = APIRouter()
router.include_router(health.router)
router.include_router(runs.router)
router.include_router(evaluations.router)
router.include_router(regressions.router)
router.include_router(reports.router)
router.include_router(notifications.router)
router.include_router(pipeline.router)
router.include_router(config.router)
router.include_router(prompts.router)
router.include_router(datasets.router)

__all__ = ["router"]
