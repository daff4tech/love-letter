"""Endpoint aset: detail dan penghapusan."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.events import bus
from app.core.storage import storage
from app.models.orm import Asset
from app.schemas.api import AssetOut
from app.services.project_service import asset_out

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.get("/{asset_id}", response_model=AssetOut)
def get_asset(asset_id: str, db: Session = Depends(get_db)) -> AssetOut:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(404, "Aset tidak ditemukan.")
    return AssetOut(**asset_out(asset))


@router.delete("/{asset_id}")
def delete_asset(asset_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(404, "Aset tidak ditemukan.")
    project_id, path = asset.project_id, asset.path
    db.delete(asset)
    db.commit()
    storage.delete(path)
    bus.publish("asset.deleted", {"asset_id": asset_id}, project_id)
    return {"deleted": asset_id}
