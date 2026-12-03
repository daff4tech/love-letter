"""Endpoint proyek: proyek, tahap, scene, karakter, dan aset."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_engine, get_worker
from app.core.db import get_db
from app.core.events import bus
from app.core.storage import storage
from app.models.orm import Asset, Character, Project, Scene, Stage, StageVersion
from app.schemas.api import (
    AssetOut,
    CharacterOut,
    CharacterUpdate,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    SceneCreate,
    SceneOut,
    SceneRegenerate,
    SceneReorder,
    SceneUpdate,
    StageDataUpdate,
    StageOut,
    StageVersionOut,
)
from app.schemas.stage_data import SceneSpec
from app.services.project_service import (
    apply_scene_spec,
    asset_out,
    current_asset,
    dirty_stages,
    earliest_stage,
    ensure_stages,
    latest_version,
    mark_stale,
    ordered_scenes,
    save_version,
    stage_map,
)
from app.services.workflow.stages import STAGES

router = APIRouter(prefix="/api/projects", tags=["projects"])

_AGENT_BY_STAGE = {definition.key: definition.agent for definition in STAGES}


# --- serialisasi ---------------------------------------------------------------


def _project(db: Session, project_id: str) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return project


def _scene(db: Session, project_id: str, scene_id: str) -> Scene:
    scene = db.get(Scene, scene_id)
    if scene is None or scene.project_id != project_id:
        raise HTTPException(404, "Scene tidak ditemukan.")
    return scene


def _stage_out(db: Session, stage: Stage) -> StageOut:
    version = latest_version(db, stage.project_id, stage.key)
    return StageOut(
        id=stage.id,
        key=stage.key,
        name=stage.name,
        order_index=stage.order_index,
        status=stage.status,
        needs_approval=stage.needs_approval,
        error=stage.error,
        updated_at=stage.updated_at,
        version_no=version.version_no if version else 0,
        data=dict(version.data or {}) if version else {},
        agent=_AGENT_BY_STAGE.get(stage.key),
    )


def _project_out(db: Session, project: Project) -> ProjectOut:
    stages = sorted(stage_map(db, project.id).values(), key=lambda stage: stage.order_index)
    scene_count = db.query(Scene.id).filter(Scene.project_id == project.id).count()
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        idea=project.idea,
        language=project.language,
        mode=project.mode,
        status=project.status,
        settings=project.settings or {},
        created_at=project.created_at,
        updated_at=project.updated_at,
        stage_summary={stage.key: stage.status for stage in stages},
        scene_count=scene_count,
        has_final=current_asset(db, project.id, "final") is not None,
    )


def _scene_out(db: Session, scene: Scene) -> SceneOut:
    assets: dict[str, list[dict[str, Any]]] = {}
    rows = (
        db.query(Asset)
        .filter(Asset.project_id == scene.project_id, Asset.scene_id == scene.id, Asset.is_current.is_(True))
        .order_by(Asset.version_no)
        .all()
    )
    for asset in rows:
        assets.setdefault(asset.kind, []).append(asset_out(asset))
    return SceneOut(
        id=scene.id,
        project_id=scene.project_id,
        order_index=scene.order_index,
        spec=scene.spec or {},
        status=scene.status,
        revision=scene.revision,
        updated_at=scene.updated_at,
        assets=assets,
    )


def _character_out(db: Session, character: Character) -> CharacterOut:
    rows = (
        db.query(Asset)
        .filter(
            Asset.project_id == character.project_id,
            Asset.kind == "reference",
            Asset.is_current.is_(True),
        )
        .all()
    )
    references = [
        asset_out(asset) for asset in rows if (asset.meta or {}).get("character_id") == character.id
    ]
    return CharacterOut(
        id=character.id,
        name=character.name,
        spec=character.spec or {},
        revision=character.revision,
        updated_at=character.updated_at,
        references=references,
    )


# --- proyek -------------------------------------------------------------------


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)) -> list[ProjectOut]:
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return [_project_out(db, project) for project in projects]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)) -> ProjectOut:
    project = Project(
        name=body.name,
        idea=body.idea,
        description=body.description,
        language=body.language,
        mode=body.mode,
        settings=body.settings,
    )
    db.add(project)
    db.commit()
    ensure_stages(db, project)
    save_version(
        db, project.id, "create_project",
        {"name": project.name, "description": project.description, "language": project.language},
        note="Proyek dibuat", created_by="user",
    )
    if project.idea.strip():
        save_version(db, project.id, "idea", {"idea": project.idea}, note="Ide awal", created_by="user")
    return _project_out(db, project)


@router.get("/{project_id}")
def get_project(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    project = _project(db, project_id)
    stages = sorted(stage_map(db, project.id).values(), key=lambda stage: stage.order_index)
    characters = (
        db.query(Character).filter(Character.project_id == project.id).order_by(Character.id).all()
    )
    assets = (
        db.query(Asset)
        .filter(Asset.project_id == project.id, Asset.is_current.is_(True))
        .order_by(Asset.kind, Asset.version_no)
        .all()
    )
    return {
        "project": _project_out(db, project),
        "stages": [_stage_out(db, stage) for stage in stages],
        "scenes": [_scene_out(db, scene) for scene in ordered_scenes(db, project.id)],
        "characters": [_character_out(db, character) for character in characters],
        "assets": [asset_out(asset) for asset in assets],
    }


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: str, body: ProjectUpdate, db: Session = Depends(get_db)) -> ProjectOut:
    project = _project(db, project_id)
    for field in ("name", "description", "language", "mode", "settings"):
        value = getattr(body, field)
        if value is not None:
            setattr(project, field, value)
    idea_changed = body.idea is not None and body.idea != project.idea
    if idea_changed:
        project.idea = body.idea or ""
    db.commit()
    if idea_changed:
        save_version(db, project.id, "idea", {"idea": project.idea}, note="Ide diperbarui", created_by="user")
        mark_stale(db, project.id, "idea")
    bus.publish("project.updated", {"project_id": project.id}, project.id)
    return _project_out(db, project)


@router.delete("/{project_id}")
def delete_project(
    project_id: str, db: Session = Depends(get_db), engine: Any = Depends(get_engine)
) -> dict[str, Any]:
    project = _project(db, project_id)
    engine.cancel(db, project_id)
    db.delete(project)
    db.commit()
    storage.delete_project(project_id)
    return {"deleted": project_id}


# --- tahap --------------------------------------------------------------------


@router.get("/{project_id}/stages", response_model=list[StageOut])
def list_stages(project_id: str, db: Session = Depends(get_db)) -> list[StageOut]:
    project = _project(db, project_id)
    stages = sorted(stage_map(db, project.id).values(), key=lambda stage: stage.order_index)
    return [_stage_out(db, stage) for stage in stages]


@router.get("/{project_id}/stages/{key}", response_model=StageOut)
def get_stage(project_id: str, key: str, db: Session = Depends(get_db)) -> StageOut:
    project = _project(db, project_id)
    stage = stage_map(db, project.id).get(key)
    if stage is None:
        raise HTTPException(404, f"Tahap '{key}' tidak dikenal.")
    return _stage_out(db, stage)


@router.put("/{project_id}/stages/{key}/data", response_model=StageOut)
def update_stage_data(
    project_id: str, key: str, body: StageDataUpdate, db: Session = Depends(get_db)
) -> StageOut:
    project = _project(db, project_id)
    stage = stage_map(db, project.id).get(key)
    if stage is None:
        raise HTTPException(404, f"Tahap '{key}' tidak dikenal.")
    if key == "idea":
        project.idea = str(body.data.get("idea", project.idea))
        db.commit()
    save_version(db, project.id, key, body.data, note=body.note, created_by="user")
    mark_stale(db, project.id, key)
    return _stage_out(db, stage)


@router.get("/{project_id}/stages/{key}/versions", response_model=list[StageVersionOut])
def list_stage_versions(project_id: str, key: str, db: Session = Depends(get_db)) -> list[StageVersionOut]:
    project = _project(db, project_id)
    stage = stage_map(db, project.id).get(key)
    if stage is None:
        raise HTTPException(404, f"Tahap '{key}' tidak dikenal.")
    versions = (
        db.query(StageVersion)
        .filter(StageVersion.stage_id == stage.id)
        .order_by(StageVersion.version_no.desc())
        .all()
    )
    return [
        StageVersionOut(
            id=version.id,
            version_no=version.version_no,
            note=version.note,
            created_by=version.created_by,
            created_at=version.created_at,
            data=version.data or {},
        )
        for version in versions
    ]


@router.post("/{project_id}/stages/{key}/versions/{version_no}/restore", response_model=StageOut)
def restore_stage_version(
    project_id: str, key: str, version_no: int, db: Session = Depends(get_db)
) -> StageOut:
    project = _project(db, project_id)
    stage = stage_map(db, project.id).get(key)
    if stage is None:
        raise HTTPException(404, f"Tahap '{key}' tidak dikenal.")
    target = (
        db.query(StageVersion)
        .filter(StageVersion.stage_id == stage.id, StageVersion.version_no == version_no)
        .one_or_none()
    )
    if target is None:
        raise HTTPException(404, f"Versi {version_no} tidak ditemukan.")
    save_version(
        db, project.id, key, dict(target.data or {}),
        note=f"Pulihkan versi {version_no}", created_by="restore",
    )
    if key == "idea":
        project.idea = str((target.data or {}).get("idea", project.idea))
        db.commit()
    mark_stale(db, project.id, key)
    return _stage_out(db, stage)


@router.post("/{project_id}/stages/{key}/run")
def run_stage(
    project_id: str,
    key: str,
    options: dict[str, Any] | None = Body(default=None),
    db: Session = Depends(get_db),
    engine: Any = Depends(get_engine),
    worker: Any = Depends(get_worker),
) -> dict[str, Any]:
    _project(db, project_id)
    try:
        job = engine.enqueue_stage(db, project_id, key, options or {})
    except Exception as exc:  # noqa: BLE001 - validasi tahap (KeyError) dan proyek
        raise HTTPException(400, str(exc)) from exc
    worker.notify()
    return {"job_id": job.id, "status": job.status}


# --- scene --------------------------------------------------------------------


@router.get("/{project_id}/scenes", response_model=list[SceneOut])
def list_scenes(project_id: str, db: Session = Depends(get_db)) -> list[SceneOut]:
    _project(db, project_id)
    return [_scene_out(db, scene) for scene in ordered_scenes(db, project_id)]


@router.post("/{project_id}/scenes", response_model=SceneOut, status_code=201)
def create_scene(project_id: str, body: SceneCreate, db: Session = Depends(get_db)) -> SceneOut:
    _project(db, project_id)
    scenes = ordered_scenes(db, project_id)
    index = len(scenes)
    if body.after_scene_id:
        for position, scene in enumerate(scenes):
            if scene.id == body.after_scene_id:
                index = position + 1
                break
    for scene in scenes[index:]:
        scene.order_index += 1
    scene = Scene(project_id=project_id, order_index=index, spec=body.spec.model_dump(mode="json"))
    db.add(scene)
    db.commit()
    mark_stale(db, project_id, "images")
    bus.publish("scene.updated", {"scene_id": scene.id, "action": "created"}, project_id)
    return _scene_out(db, scene)


@router.post("/{project_id}/scenes/reorder", response_model=list[SceneOut])
def reorder_scenes(project_id: str, body: SceneReorder, db: Session = Depends(get_db)) -> list[SceneOut]:
    _project(db, project_id)
    scenes = {scene.id: scene for scene in ordered_scenes(db, project_id)}
    order = [scenes[scene_id] for scene_id in body.scene_ids if scene_id in scenes]
    order += [scene for scene_id, scene in scenes.items() if scene_id not in set(body.scene_ids)]
    for index, scene in enumerate(order):
        scene.order_index = index
    db.commit()
    mark_stale(db, project_id, "images")
    bus.publish("scene.updated", {"action": "reordered"}, project_id)
    return [_scene_out(db, scene) for scene in ordered_scenes(db, project_id)]


@router.patch("/{project_id}/scenes/{scene_id}", response_model=SceneOut)
def update_scene(
    project_id: str, scene_id: str, body: SceneUpdate, db: Session = Depends(get_db)
) -> SceneOut:
    _project(db, project_id)
    scene = _scene(db, project_id, scene_id)
    old = dict(scene.spec or {})
    if body.spec is not None:
        new = SceneSpec.model_validate(body.spec).model_dump(mode="json")
        apply_scene_spec(scene, new)
        scene.revision = (scene.revision or 1) + 1
        db.commit()
        earliest = earliest_stage(dirty_stages(old, new))
        if earliest:
            mark_stale(db, project_id, earliest)
    bus.publish("scene.updated", {"scene_id": scene.id, "action": "updated"}, project_id)
    return _scene_out(db, scene)


@router.delete("/{project_id}/scenes/{scene_id}")
def delete_scene(project_id: str, scene_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    _project(db, project_id)
    scene = _scene(db, project_id, scene_id)
    for asset in list(scene.assets):
        storage.delete(asset.path)
    db.delete(scene)
    db.commit()
    for index, remaining in enumerate(ordered_scenes(db, project_id)):
        remaining.order_index = index
    db.commit()
    mark_stale(db, project_id, "images")
    bus.publish("scene.updated", {"scene_id": scene_id, "action": "deleted"}, project_id)
    return {"deleted": scene_id}


@router.post("/{project_id}/scenes/{scene_id}/regenerate")
def regenerate_scene(
    project_id: str,
    scene_id: str,
    body: SceneRegenerate,
    db: Session = Depends(get_db),
    engine: Any = Depends(get_engine),
    worker: Any = Depends(get_worker),
) -> dict[str, Any]:
    _project(db, project_id)
    _scene(db, project_id, scene_id)
    overrides = {
        field: value
        for field, value in body.model_dump().items()
        if value is not None and field not in {"stage", "recompose"}
    }
    job = engine.enqueue_scene(
        db, project_id, scene_id, body.stage, overrides, chain=True, rerun_edit=body.recompose
    )
    worker.notify()
    return {"job_id": job.id, "status": job.status, "stage": body.stage, "scene_id": scene_id}


# --- karakter -----------------------------------------------------------------


@router.get("/{project_id}/characters", response_model=list[CharacterOut])
def list_characters(project_id: str, db: Session = Depends(get_db)) -> list[CharacterOut]:
    _project(db, project_id)
    characters = db.query(Character).filter(Character.project_id == project_id).order_by(Character.id).all()
    return [_character_out(db, character) for character in characters]


@router.patch("/{project_id}/characters/{character_id}", response_model=CharacterOut)
def update_character(
    project_id: str, character_id: str, body: CharacterUpdate, db: Session = Depends(get_db)
) -> CharacterOut:
    _project(db, project_id)
    character = db.get(Character, character_id)
    if character is None or character.project_id != project_id:
        raise HTTPException(404, "Karakter tidak ditemukan.")
    spec = dict(body.spec)
    if spec.get("name"):
        character.name = str(spec["name"])
    character.spec = spec
    character.revision = (character.revision or 1) + 1
    db.commit()
    mark_stale(db, project_id, "images")
    bus.publish("character.updated", {"character_id": character.id}, project_id)
    return _character_out(db, character)


@router.delete("/{project_id}/characters/{character_id}")
def delete_character(project_id: str, character_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    _project(db, project_id)
    character = db.get(Character, character_id)
    if character is None or character.project_id != project_id:
        raise HTTPException(404, "Karakter tidak ditemukan.")
    db.delete(character)
    db.commit()
    mark_stale(db, project_id, "images")
    return {"deleted": character_id}


# --- aset ---------------------------------------------------------------------


@router.get("/{project_id}/assets", response_model=list[AssetOut])
def list_assets(
    project_id: str,
    kind: str | None = None,
    scene_id: str | None = None,
    current: bool = True,
    db: Session = Depends(get_db),
) -> list[AssetOut]:
    _project(db, project_id)
    query = db.query(Asset).filter(Asset.project_id == project_id)
    if kind:
        query = query.filter(Asset.kind == kind)
    if scene_id:
        query = query.filter(Asset.scene_id == scene_id)
    if current:
        query = query.filter(Asset.is_current.is_(True))
    assets = query.order_by(Asset.kind, Asset.scene_id, Asset.version_no.desc()).all()
    return [AssetOut(**asset_out(asset)) for asset in assets]
