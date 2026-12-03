"""Router API D4-AI Studio."""

from fastapi import APIRouter, Depends

from app.api import assets, auth, health, models, projects, workflows
from app.api.deps import require_auth

router = APIRouter()

# Publik: kesehatan dan autentikasi.
router.include_router(auth.router)
router.include_router(health.router)

# Terlindungi (hanya bila autentikasi diaktifkan).
protected = APIRouter(dependencies=[Depends(require_auth)])
protected.include_router(projects.router)
protected.include_router(assets.router)
protected.include_router(workflows.router)
protected.include_router(models.router)
router.include_router(protected)

__all__ = ["router"]
