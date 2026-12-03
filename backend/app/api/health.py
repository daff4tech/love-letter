"""Endpoint kesehatan: aplikasi, database, FFmpeg, worker, dan adapter model."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import auth_enabled, get_ctx
from app.core.db import get_db
from app.core.ffmpeg import ffmpeg_version
from app.services.types import NotAvailable

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    ctx = request.app.state.ctx
    try:
        db.execute(text("SELECT 1"))
        database = {"ok": True}
    except Exception as exc:  # pragma: no cover
        database = {"ok": False, "detail": str(exc)}
    worker = request.app.state.worker
    return {
        "status": "ok" if database["ok"] else "degraded",
        "app": ctx.settings.app_name,
        "version": ctx.settings.version,
        "mode": ctx.app_settings.get("mode", "local", db),
        "database": database,
        "ffmpeg": {"ok": not ffmpeg_version().startswith("tidak tersedia"), "version": ffmpeg_version()},
        "worker": {"running": worker.running, "active_jobs": worker.active_jobs},
        "resources": ctx.resources.snapshot(),
        "auth_enabled": auth_enabled(request, db),
    }


@router.get("/models")
async def models_health(request: Request) -> dict[str, Any]:
    registry = request.app.state.ctx.registry
    entries = registry.catalog()
    results = await asyncio.gather(*(registry.health(entry["key"]) for entry in entries))
    return {
        "models": [
            {"key": entry["key"], "name": entry["name"], "category": entry["category"],
             "status": entry["status"], **health.to_dict()}
            for entry, health in zip(entries, results)
        ]
    }


@router.get("/models/{key}")
async def model_health(key: str, ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    try:
        entry = ctx.registry.describe(ctx.registry.entry(key))
    except NotAvailable as exc:
        raise HTTPException(404, str(exc)) from exc
    health = await ctx.registry.health(key)
    return {"key": key, "status": entry["status"], **health.to_dict()}
