"""Endpoint Model Library: katalog model, provider, pengaturan, dan pratinjau TTS."""

from __future__ import annotations

import re
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_ctx
from app.core.db import get_db
from app.core.security import random_id
from app.models.orm import Provider
from app.schemas.api import ProviderKeyUpdate, ProviderOut, SettingsUpdate, TTSPreviewRequest
from app.seed.catalog import MODELS, model_by_key
from app.services.audio.utils import write_audio
from app.services.settings_service import CATEGORIES, DEFAULTS
from app.services.types import NotAvailable, ProviderError

router = APIRouter(prefix="/api", tags=["models"])

_RESOLUTION = re.compile(r"^\d{2,4}x\d{2,4}$")
_SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


# --- model --------------------------------------------------------------------


@router.get("/models")
def list_models(category: str | None = None, ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    return {"models": ctx.registry.catalog(category), "categories": CATEGORIES}


@router.get("/models/{key}")
def get_model(key: str, ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    try:
        return ctx.registry.describe(ctx.registry.entry(key))
    except NotAvailable as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/models/{key}/test")
async def test_model(key: str, ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    try:
        ctx.registry.entry(key)
    except NotAvailable as exc:
        raise HTTPException(404, str(exc)) from exc
    health = await ctx.registry.health(key)
    return {"key": key, **health.to_dict()}


# --- provider -----------------------------------------------------------------


def _provider_out(row: Provider, configured: dict[str, str], defaults: set[str]) -> ProviderOut:
    return ProviderOut(
        key=row.key,
        name=row.name,
        categories=row.categories or [],
        base_url=row.base_url,
        auth_style=row.auth_style,
        enabled=row.enabled,
        requires_key=row.requires_key,
        tested=row.tested,
        docs_url=row.docs_url,
        key_url=row.key_url,
        free_tier_note=row.free_tier_note,
        notes=row.notes,
        configured=row.key in configured,
        hint=configured.get(row.key, ""),
        is_default=row.key in defaults,
    )


def _default_provider_keys(ctx: Any, db: Session) -> set[str]:
    keys: set[str] = set()
    for category in CATEGORIES:
        for mode in ("local", "free_cloud"):
            model_key = ctx.app_settings.model_default(category, mode, db)
            entry = model_by_key(model_key) if model_key else None
            if entry and entry.get("provider_key"):
                keys.add(entry["provider_key"])
    return keys


@router.get("/providers", response_model=list[ProviderOut])
def list_providers(db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)) -> list[ProviderOut]:
    configured = ctx.secrets.configured_map(db)
    defaults = _default_provider_keys(ctx, db)
    rows = db.query(Provider).order_by(Provider.sort_order, Provider.key).all()
    return [_provider_out(row, configured, defaults) for row in rows]


@router.put("/providers/{key}/key")
def set_provider_key(
    key: str, body: ProviderKeyUpdate, db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)
) -> dict[str, Any]:
    row = db.get(Provider, key)
    if row is None:
        raise HTTPException(404, f"Provider '{key}' tidak dikenal.")
    if body.base_url is not None:
        row.base_url = body.base_url
    ctx.secrets.set(key, body.api_key, db)
    db.commit()
    return {"key": key, "configured": True, "hint": ctx.secrets.hint(key, db)}


@router.delete("/providers/{key}/key")
def delete_provider_key(
    key: str, db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)
) -> dict[str, Any]:
    if db.get(Provider, key) is None:
        raise HTTPException(404, f"Provider '{key}' tidak dikenal.")
    ctx.secrets.delete(key, db)
    return {"key": key, "configured": False}


@router.post("/providers/{key}/test")
async def test_provider(key: str, db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    """Uji koneksi: panggil endpoint ringan tiap model yang memakai provider ini."""
    if db.get(Provider, key) is None:
        raise HTTPException(404, f"Provider '{key}' tidak dikenal.")
    results = []
    for entry in MODELS:
        if entry.get("provider_key") != key:
            continue
        health = await ctx.registry.health(entry["key"])
        results.append({"key": entry["key"], "name": entry["name"], **health.to_dict()})
    return {"provider": key, "ok": any(item["ok"] for item in results), "results": results}


# --- pengaturan ---------------------------------------------------------------


def _validate_settings(values: dict[str, Any]) -> None:
    if "mode" in values and values["mode"] not in {"local", "free_cloud", "hybrid"}:
        raise HTTPException(400, "Mode harus salah satu dari: local, free_cloud, hybrid.")
    for field in ("defaults", "cloud_defaults"):
        mapping = values.get(field)
        if mapping is None:
            continue
        if not isinstance(mapping, dict):
            raise HTTPException(400, f"'{field}' harus berupa objek kategori → kunci model.")
        for category, model_key in mapping.items():
            if not model_key:
                continue
            entry = model_by_key(model_key)
            if entry is None or entry["category"] != category:
                raise HTTPException(
                    400, f"Model '{model_key}' tidak valid untuk kategori '{category}'."
                )
    if "resolution" in values and not _RESOLUTION.match(str(values["resolution"])):
        raise HTTPException(400, "Resolusi harus berformat LEBARxTINGGI, mis. 1280x720.")
    if "fps" in values:
        try:
            fps = int(values["fps"])
        except (TypeError, ValueError) as exc:
            raise HTTPException(400, "FPS harus berupa angka.") from exc
        if not 12 <= fps <= 60:
            raise HTTPException(400, "FPS harus di antara 12 dan 60.")


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    return {"values": ctx.app_settings.all(db), "categories": CATEGORIES, "defaults": DEFAULTS}


@router.put("/settings")
def update_settings(
    body: SettingsUpdate, db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)
) -> dict[str, Any]:
    _validate_settings(body.values)
    values = ctx.app_settings.set(body.values, db)
    for name, capacity in (values.get("resources") or {}).items():
        try:
            ctx.resources.set_capacity(name, int(capacity))
        except (TypeError, ValueError):  # pragma: no cover
            continue
    return {"values": values}


@router.post("/settings/reset")
def reset_settings(db: Session = Depends(get_db), ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    values = ctx.app_settings.reset(db)
    return {"values": values}


# --- TTS ----------------------------------------------------------------------


@router.get("/tts/voices")
async def tts_voices(ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    try:
        key, tts = await ctx.registry.resolve("tts")
    except (NotAvailable, ProviderError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"adapter": key, "voices": [asdict(voice) for voice in tts.voices()]}


@router.post("/tts/preview")
async def tts_preview(body: TTSPreviewRequest, ctx: Any = Depends(get_ctx)) -> dict[str, Any]:
    try:
        key, tts = await ctx.registry.resolve("tts", body.model)
    except (NotAvailable, ProviderError) as exc:
        raise HTTPException(400, str(exc)) from exc
    try:
        result = await tts.synthesize(body.text, speaker=body.speaker, speed=body.speed, lang=body.lang)
    except (NotAvailable, ProviderError) as exc:
        raise HTTPException(400, str(exc)) from exc
    name = f"tts_{random_id('p', 10)}.wav"
    directory = Path(ctx.settings.data_dir) / "previews"
    directory.mkdir(parents=True, exist_ok=True)
    write_audio(directory / name, result.samples, result.sample_rate)
    return {
        "url": f"/api/previews/{name}",
        "duration": round(result.duration, 3),
        "provider": result.provider,
        "model": result.model,
        "adapter": key,
    }


@router.get("/previews/{name}")
def get_preview(name: str, ctx: Any = Depends(get_ctx)) -> FileResponse:
    if not _SAFE_NAME.match(name):
        raise HTTPException(400, "Nama berkas tidak valid.")
    path = (Path(ctx.settings.data_dir) / "previews" / name).resolve()
    if not path.is_file() or path.parent != (Path(ctx.settings.data_dir) / "previews").resolve():
        raise HTTPException(404, "Pratinjau tidak ditemukan.")
    return FileResponse(path, media_type="audio/wav")
