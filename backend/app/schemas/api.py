"""Skema request/response API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.stage_data import SceneSpec

Mode = Literal["local", "free_cloud", "hybrid"]


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    idea: str = ""
    description: str = ""
    language: str = "auto"
    mode: Mode = "local"
    settings: dict[str, Any] = Field(default_factory=dict)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    idea: str | None = None
    description: str | None = None
    language: str | None = None
    mode: Mode | None = None
    settings: dict[str, Any] | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str
    idea: str
    language: str
    mode: str
    status: str
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    stage_summary: dict[str, str] = Field(default_factory=dict)
    scene_count: int = 0
    has_final: bool = False


class StageOut(BaseModel):
    id: str
    key: str
    name: str
    order_index: int
    status: str
    needs_approval: bool
    error: str | None = None
    updated_at: datetime
    version_no: int = 0
    data: dict[str, Any] = Field(default_factory=dict)
    agent: str | None = None


class StageVersionOut(BaseModel):
    id: str
    version_no: int
    note: str
    created_by: str
    created_at: datetime
    data: dict[str, Any]


class StageDataUpdate(BaseModel):
    data: dict[str, Any]
    note: str = "Edit manual"


class SceneCreate(BaseModel):
    spec: SceneSpec
    after_scene_id: str | None = None


class SceneUpdate(BaseModel):
    spec: dict[str, Any] | None = None
    note: str = "Edit manual"


class SceneOut(BaseModel):
    id: str
    project_id: str
    order_index: int
    spec: dict[str, Any]
    status: str
    revision: int
    updated_at: datetime
    assets: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)


class SceneReorder(BaseModel):
    scene_ids: list[str]


class SceneRegenerate(BaseModel):
    stage: Literal["images", "animation", "voice", "audio"]
    prompt: str | None = None
    negative_prompt: str | None = None
    animation_prompt: str | None = None
    model: str | None = None
    duration_sec: float | None = None
    speaker: int | None = None
    speed: float | None = None
    seed: int | None = None
    recompose: bool = True


class CharacterOut(BaseModel):
    id: str
    name: str
    spec: dict[str, Any]
    revision: int
    updated_at: datetime
    references: list[dict[str, Any]] = Field(default_factory=list)


class CharacterUpdate(BaseModel):
    spec: dict[str, Any]


class AssetOut(BaseModel):
    id: str
    project_id: str
    scene_id: str | None
    kind: str
    name: str
    url: str
    mime: str
    size_bytes: int
    meta: dict[str, Any]
    version_no: int
    is_current: bool
    provider: str
    model: str
    created_at: datetime


class WorkflowRunRequest(BaseModel):
    from_stage: str | None = None
    to_stage: str | None = None
    force: bool = False
    review: bool = False
    auto_fix: bool = False


class WorkflowApprove(BaseModel):
    stage: str | None = None
    note: str = ""


class AgentRunOut(BaseModel):
    id: str
    project_id: str
    stage_key: str
    agent_key: str
    agent_name: str
    status: str
    input: dict[str, Any]
    output: dict[str, Any]
    error: str | None
    attempt: int
    job_id: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime


class AgentLogOut(BaseModel):
    id: int
    agent_run_id: str
    level: str
    message: str
    created_at: datetime


class JobOut(BaseModel):
    id: str
    project_id: str | None
    kind: str
    stage_key: str | None
    payload: dict[str, Any]
    status: str
    priority: int
    resource: str
    attempts: int
    max_attempts: int
    progress: float
    message: str
    error: str | None
    result: dict[str, Any]
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class ProviderKeyUpdate(BaseModel):
    api_key: str = Field(min_length=4)
    base_url: str | None = None


class ProviderOut(BaseModel):
    key: str
    name: str
    categories: list[str]
    base_url: str
    auth_style: str
    enabled: bool
    requires_key: bool
    tested: bool
    docs_url: str
    key_url: str
    free_tier_note: str
    notes: str
    configured: bool
    hint: str
    is_default: bool = False


class SettingsUpdate(BaseModel):
    values: dict[str, Any]


class LoginRequest(BaseModel):
    username: str = "admin"
    password: str


class PasswordSetup(BaseModel):
    username: str = "admin"
    password: str = Field(min_length=6)


class TTSPreviewRequest(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    speaker: int = 0
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    lang: str = "id"
    model: str | None = None
