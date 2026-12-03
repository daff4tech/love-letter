"""Aplikasi FastAPI D4-AI Studio."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import PurePosixPath
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import router as api_router
from app.context import build_context
from app.core.config import get_settings
from app.core.db import init_db, new_session
from app.core.logging import configure_logging
from app.seed import seed_providers
from app.services.workflow.engine import WorkflowEngine
from app.services.workflow.worker import Worker


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    settings.ensure_dirs()
    init_db()
    db = new_session()
    try:
        seed_providers(db)
    finally:
        db.close()
    ctx = build_context(settings)
    ctx.engine = WorkflowEngine(ctx)
    ctx.worker = Worker(ctx, ctx.engine)
    app.state.ctx = ctx
    app.state.engine = ctx.engine
    app.state.worker = ctx.worker
    await ctx.worker.start()
    try:
        yield
    finally:
        await ctx.worker.stop()
        await ctx.registry.close_all()


def create_app() -> FastAPI:
    settings = get_settings()
    settings.ensure_dirs()
    app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    # Hanya direktori aset proyek yang diekspos (bukan database atau log).
    app.mount("/media/projects", StaticFiles(directory=str(settings.projects_dir)), name="media")

    dist = settings.frontend_dist
    if settings.serve_frontend and dist.is_dir() and (dist / "index.html").is_file():
        assets_dir = dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")
        root = dist.resolve()

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa(full_path: str) -> Any:
            # Endpoint API dan media yang tidak dikenal harus 404, bukan HTML.
            if full_path.startswith(("api/", "media/")):
                raise HTTPException(404, "Tidak ditemukan.")
            candidate = (root / full_path).resolve()
            if full_path and candidate.is_file() and root in candidate.parents:
                return FileResponse(candidate)
            # Rute SPA tidak punya ekstensi berkas; permintaan berkas lain yang tidak
            # ada (mis. /d4ai.db) ditolak agar tidak dijawab dengan index.html.
            if PurePosixPath(full_path).suffix:
                raise HTTPException(404, "Berkas tidak ditemukan.")
            return FileResponse(root / "index.html")

    else:

        @app.get("/", include_in_schema=False)
        async def root_info() -> JSONResponse:
            return JSONResponse(
                {
                    "app": settings.app_name,
                    "version": settings.version,
                    "docs": "/docs",
                    "api": "/api/health",
                    "frontend": "belum dibangun (jalankan `npm run build` di frontend/)",
                }
            )

    return app


app = create_app()
