"""Layanan domain proyek: tahap, versi, scene, karakter, dan aset."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.events import bus
from app.core.storage import storage
from app.models.orm import Asset, Character, Project, Scene, Stage, StageVersion, new_id
from app.schemas.stage_data import SceneSpec
from app.services.workflow.stages import STAGES, order_of, sort_stage_keys

# Bidang scene → tahap yang harus dijalankan ulang bila bidang itu berubah.
FIELD_STAGES: dict[str, str] = {
    "title": "images",
    "visual": "images",
    "shot": "images",
    "image_prompt": "images",
    "negative_prompt": "images",
    "seed": "images",
    "narration": "voice",
    "dialogue": "voice",
    "animation_prompt": "animation",
    "camera": "animation",
    "duration_sec": "animation",
    "sfx": "audio",
    "ambience": "audio",
    "music_mood": "audio",
}


# --- tahap & versi -----------------------------------------------------------


def ensure_stages(db: Session, project: Project) -> dict[str, Stage]:
    existing = {stage.key: stage for stage in db.query(Stage).filter(Stage.project_id == project.id).all()}
    for definition in STAGES:
        if definition.key not in existing:
            stage = Stage(
                project_id=project.id,
                key=definition.key,
                name=definition.name,
                order_index=definition.order,
                status="pending",
            )
            db.add(stage)
            existing[definition.key] = stage
    db.commit()
    return existing


def stage_map(db: Session, project_id: str) -> dict[str, Stage]:
    return {stage.key: stage for stage in db.query(Stage).filter(Stage.project_id == project_id).all()}


def latest_version(db: Session, project_id: str, key: str) -> StageVersion | None:
    stage = db.query(Stage).filter(Stage.project_id == project_id, Stage.key == key).one_or_none()
    if stage is None:
        return None
    return (
        db.query(StageVersion)
        .filter(StageVersion.stage_id == stage.id)
        .order_by(StageVersion.version_no.desc())
        .first()
    )


def latest_data(db: Session, project_id: str, key: str) -> dict[str, Any]:
    version = latest_version(db, project_id, key)
    return dict(version.data or {}) if version else {}


def save_version(
    db: Session,
    project_id: str,
    key: str,
    data: dict[str, Any],
    *,
    note: str = "",
    created_by: str = "agent",
    agent_run_id: str | None = None,
    status: str = "completed",
) -> StageVersion:
    """Simpan snapshot baru (immutable) dan tandai tahap selesai."""
    stage = db.query(Stage).filter(Stage.project_id == project_id, Stage.key == key).one()
    current = db.query(func.max(StageVersion.version_no)).filter(StageVersion.stage_id == stage.id).scalar() or 0
    version = StageVersion(
        stage_id=stage.id,
        project_id=project_id,
        version_no=int(current) + 1,
        data=data,
        note=note,
        created_by=created_by,
        agent_run_id=agent_run_id,
    )
    db.add(version)
    stage.status = status
    stage.error = None
    db.commit()
    bus.publish(
        "stage.updated",
        {"stage": key, "status": status, "version_no": version.version_no, "note": note},
        project_id,
    )
    return version


# --- scene -------------------------------------------------------------------


def ordered_scenes(db: Session, project_id: str) -> list[Scene]:
    return (
        db.query(Scene)
        .filter(Scene.project_id == project_id)
        .order_by(Scene.order_index, Scene.id)
        .all()
    )


def scene_spec(scene: Scene) -> SceneSpec:
    try:
        return SceneSpec.model_validate(scene.spec or {})
    except Exception:  # pragma: no cover - data lama yang tidak valid
        return SceneSpec()


def apply_scene_spec(scene: Scene, spec: SceneSpec | dict[str, Any]) -> None:
    model = spec if isinstance(spec, SceneSpec) else SceneSpec.model_validate(spec)
    scene.spec = model.model_dump(mode="json")


def dirty_stages(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Tahap yang perlu dijalankan ulang akibat perubahan spec scene."""
    old = old or {}
    new = new or {}
    dirty: set[str] = set()
    for field, stage in FIELD_STAGES.items():
        if old.get(field) != new.get(field):
            dirty.add(stage)
    return sort_stage_keys(dirty)


def earliest_stage(stages: list[str]) -> str | None:
    return min(stages, key=order_of) if stages else None


def mark_stale(db: Session, project_id: str, from_stage: str, *, include: bool = False) -> list[str]:
    """Tandai tahap hilir sebagai pending (perlu dijalankan ulang)."""
    from app.services.workflow.stages import downstream

    stages = stage_map(db, project_id)
    keys = ([from_stage] if include else []) + downstream(from_stage)
    touched: list[str] = []
    for key in keys:
        stage = stages.get(key)
        if stage is not None and stage.status != "pending":
            stage.status = "pending"
            stage.needs_approval = False
            touched.append(key)
    db.commit()
    for key in touched:
        bus.publish("stage.updated", {"stage": key, "status": "pending", "stale": True}, project_id)
    return touched


def record_scene_regen(
    db: Session, project_id: str, stage_key: str, scene_id: str, result: dict[str, Any], note: str
) -> StageVersion | None:
    """Perbarui data tahap setelah regenerasi satu scene (versi baru, immutable)."""
    data = latest_data(db, project_id, stage_key)
    if not data:
        return None
    data = dict(data)
    if result.get("asset_id"):
        assets = dict(data.get("assets") or {})
        assets[scene_id] = result["asset_id"]
        data["assets"] = assets
    if stage_key == "voice" and result.get("lines"):
        others = [line for line in data.get("lines", []) if line.get("scene_id") != scene_id]
        data["lines"] = sorted(
            others + list(result["lines"]),
            key=lambda line: (int(line.get("scene_order", 0)), int(line.get("line_index", 0))),
        )
    return save_version(db, project_id, stage_key, data, note=note, created_by="agent")


# --- aset --------------------------------------------------------------------


def add_asset(
    db: Session,
    *,
    project_id: str,
    kind: str,
    path: Path,
    scene_id: str | None = None,
    name: str = "",
    meta: dict[str, Any] | None = None,
    provider: str = "",
    model: str = "",
    mime: str | None = None,
    group: str = "",
) -> Asset:
    """Simpan aset berversi; versi sebelumnya tetap ada tetapi tidak lagi current.

    ``group`` memisahkan beberapa aset sejenis dalam satu scene (mis. baris
    suara ke-0 dan ke-1, atau gambar referensi tiap karakter). Versi dihitung
    per ``(kind, scene_id, group)``.
    """
    path = Path(path)
    meta = dict(meta or {})
    if group:
        meta.setdefault("group", group)
    query = db.query(Asset).filter(Asset.project_id == project_id, Asset.kind == kind)
    query = query.filter(Asset.scene_id == scene_id) if scene_id else query.filter(Asset.scene_id.is_(None))
    previous = [asset for asset in query.all() if (asset.meta or {}).get("group", "") == group]
    version_no = max((asset.version_no for asset in previous), default=0) + 1
    for asset in previous:
        asset.is_current = False
    record = Asset(
        id=new_id("ast"),
        project_id=project_id,
        scene_id=scene_id,
        kind=kind,
        name=name or path.name,
        path=storage.relative(path),
        mime=mime or storage.guess_mime(path),
        size_bytes=path.stat().st_size if path.is_file() else 0,
        meta=meta,
        version_no=version_no,
        is_current=True,
        provider=provider,
        model=model,
    )
    db.add(record)
    db.commit()
    bus.publish(
        "asset.created",
        {"asset_id": record.id, "kind": kind, "scene_id": scene_id, "version_no": version_no,
         "provider": provider, "model": model, "url": storage.url(record.path)},
        project_id,
    )
    return record


def current_asset(
    db: Session, project_id: str, kind: str, scene_id: str | None = None, group: str | None = None
) -> Asset | None:
    query = db.query(Asset).filter(
        Asset.project_id == project_id, Asset.kind == kind, Asset.is_current.is_(True)
    )
    query = query.filter(Asset.scene_id == scene_id) if scene_id else query.filter(Asset.scene_id.is_(None))
    assets = query.order_by(Asset.version_no.desc()).all()
    if group is not None:
        assets = [asset for asset in assets if (asset.meta or {}).get("group", "") == group]
    return assets[0] if assets else None


def current_assets(db: Session, project_id: str, kind: str, scene_id: str | None = None) -> list[Asset]:
    """Semua aset current untuk satu kind (dan scene), urut berdasarkan ``line_index``."""
    query = db.query(Asset).filter(
        Asset.project_id == project_id, Asset.kind == kind, Asset.is_current.is_(True)
    )
    query = query.filter(Asset.scene_id == scene_id) if scene_id else query.filter(Asset.scene_id.is_(None))
    assets = query.all()
    return sorted(assets, key=lambda asset: (int((asset.meta or {}).get("line_index", 0)), asset.version_no))


def asset_path(asset: Asset) -> Path:
    return storage.absolute(asset.path)


def asset_out(asset: Asset) -> dict[str, Any]:
    return {
        "id": asset.id,
        "project_id": asset.project_id,
        "scene_id": asset.scene_id,
        "kind": asset.kind,
        "name": asset.name,
        "url": storage.url(asset.path),
        "mime": asset.mime,
        "size_bytes": asset.size_bytes,
        "meta": asset.meta or {},
        "version_no": asset.version_no,
        "is_current": asset.is_current,
        "provider": asset.provider,
        "model": asset.model,
        "created_at": asset.created_at,
    }


# --- karakter ----------------------------------------------------------------


def project_characters(db: Session, project_id: str) -> list[Character]:
    return db.query(Character).filter(Character.project_id == project_id).order_by(Character.id).all()


def character_tokens(character: Character) -> list[str]:
    spec = character.spec or {}
    tokens = [str(token) for token in spec.get("consistency_tokens") or [] if str(token).strip()]
    traits = [str(token) for token in spec.get("visual_traits") or [] if str(token).strip()]
    return tokens or traits


def reference_paths(db: Session, project_id: str, character_ids: list[str]) -> list[Path]:
    """Path gambar referensi current untuk karakter yang disebut."""
    if not character_ids:
        return []
    assets = (
        db.query(Asset)
        .filter(Asset.project_id == project_id, Asset.kind == "reference", Asset.is_current.is_(True))
        .all()
    )
    by_character = {
        (asset.meta or {}).get("character_id") or (asset.meta or {}).get("group", "").removeprefix("character:"): asset
        for asset in assets
    }
    return [asset_path(by_character[cid]) for cid in character_ids if cid in by_character]


def characters_in_scene(db: Session, project_id: str, spec: SceneSpec | dict[str, Any]) -> list[Character]:
    """Karakter yang muncul di sebuah scene (disebut di narasi/visual atau berbicara)."""
    model = spec if isinstance(spec, SceneSpec) else SceneSpec.model_validate(spec or {})
    haystack = " ".join(
        [model.title, model.narration, model.visual, model.image_prompt]
        + [line.line for line in model.dialogue]
    ).lower()
    speakers = {line.character.lower() for line in model.dialogue}
    found: list[Character] = []
    for character in project_characters(db, project_id):
        name = (character.name or "").lower()
        if name and (name in haystack or name in speakers):
            found.append(character)
    return found
