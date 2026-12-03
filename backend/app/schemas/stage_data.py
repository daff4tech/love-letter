"""Skema data untuk keluaran tiap tahap dan kontrak scene."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

# ---------------------------------------------------------------------------
# Kontrak scene (dipakai lintas tahap)
# ---------------------------------------------------------------------------


class DialogueLine(BaseModel):
    character: str = Field(description="Nama karakter yang berbicara")
    line: str = Field(description="Teks dialog")


class Shot(BaseModel):
    composition: str = ""
    angle: str = ""
    movement: str = ""
    mood: str = ""
    lighting: str = ""


class CameraMove(BaseModel):
    """Rencana gerak kamera untuk animasi non-AI (Ken Burns)."""

    direction: Literal["in", "out", "left", "right", "up", "down", "static"] = "in"
    strength: float = Field(default=0.12, ge=0.0, le=0.5)
    rotation: float = Field(default=0.0, ge=-3.0, le=3.0)

    @field_validator("strength", "rotation", mode="before")
    @classmethod
    def _coerce_numbers(cls, value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0


class VoiceLine(BaseModel):
    """Satu baris suara (narasi atau dialog) di dalam scene."""

    role: Literal["narrator", "character"] = "narrator"
    character: str = ""
    text: str = ""
    speaker: int = 0
    speed: float = 1.0
    lang: str = ""


class SceneSpec(BaseModel):
    title: str = ""
    narration: str = ""
    dialogue: list[DialogueLine] = Field(default_factory=list)
    visual: str = ""
    shot: Shot = Field(default_factory=Shot)
    duration_sec: float = Field(default=5.0, ge=1.0, le=60.0)
    sfx: list[str] = Field(default_factory=list)
    ambience: str = ""
    music_mood: str = "calm"
    image_prompt: str = ""
    negative_prompt: str = ""
    seed: int | None = None
    animation_prompt: str = ""
    camera: CameraMove = Field(default_factory=CameraMove)
    voice_lines: list[VoiceLine] = Field(default_factory=list)
    subtitle: str = ""

    @field_validator("duration_sec", mode="before")
    @classmethod
    def _coerce_duration(cls, value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 5.0


# ---------------------------------------------------------------------------
# Keluaran tahap
# ---------------------------------------------------------------------------


class IdeaData(BaseModel):
    idea: str = ""
    genre: str = ""
    audience: str = ""
    notes: str = ""


class ResearchData(BaseModel):
    concept: str
    logline: str
    genre: str
    audience: str
    appeal: list[str] = Field(default_factory=list)
    tone: str = ""
    themes: list[str] = Field(default_factory=list)
    visual_style: str = ""
    risks: list[str] = Field(default_factory=list)


class ScriptScene(BaseModel):
    title: str
    narration: str
    dialogue: list[DialogueLine] = Field(default_factory=list)


class ScriptData(BaseModel):
    title: str
    logline: str = ""
    scenes: list[ScriptScene] = Field(min_length=1, max_length=12)


class StoryboardScene(BaseModel):
    title: str
    visual: str
    shot: Shot
    duration_sec: float = 5.0
    sfx: list[str] = Field(default_factory=list)
    ambience: str = ""
    music_mood: str = "calm"


class StoryboardData(BaseModel):
    style: str = ""
    aspect_ratio: str = "16:9"
    scenes: list[StoryboardScene] = Field(min_length=1, max_length=12)


class CharacterSheet(BaseModel):
    name: str
    role: str = ""
    description: str = ""
    visual_traits: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    consistency_tokens: list[str] = Field(default_factory=list)
    voice_speaker: int | None = None
    voice_speed: float = 1.0


class CharacterData(BaseModel):
    characters: list[CharacterSheet] = Field(default_factory=list)


class ImagePrompt(BaseModel):
    title: str
    prompt: str
    negative_prompt: str = ""


class ImagePromptsData(BaseModel):
    prompts: list[ImagePrompt] = Field(default_factory=list)


class AnimationPlan(BaseModel):
    title: str
    animation_prompt: str = ""
    direction: str = "in"
    strength: float = 0.12


class AnimationPlanData(BaseModel):
    plans: list[AnimationPlan] = Field(default_factory=list)


class VoiceData(BaseModel):
    narrator_speaker: int = 0
    narrator_speed: float = 1.0
    assignments: dict[str, dict] = Field(default_factory=dict)
    lines: list[dict] = Field(default_factory=list)


class AudioData(BaseModel):
    ambience: dict[str, str] = Field(default_factory=dict)
    sfx: dict[str, list[dict]] = Field(default_factory=dict)
    music_mood: dict[str, str] = Field(default_factory=dict)
    music_gain: float = 0.22
    sfx_gain: float = 0.55


class EditData(BaseModel):
    resolution: str = "1280x720"
    fps: int = 24
    transition: str = "fade"
    transition_sec: float = 0.5
    burn_subtitles: bool = True
    subtitle_path: str = ""
    final_path: str = ""
    duration_sec: float = 0.0
    scene_durations: list[float] = Field(default_factory=list)


class QCIssue(BaseModel):
    severity: Literal["info", "warning", "error"] = "warning"
    stage: str
    scene_id: str | None = None
    message: str
    action: str = ""


class QCData(BaseModel):
    passed: bool = True
    score: float = 100.0
    issues: list[QCIssue] = Field(default_factory=list)
    checks: list[dict] = Field(default_factory=list)
    regenerate: list[dict] = Field(default_factory=list)


class FinalData(BaseModel):
    asset_id: str = ""
    path: str = ""
    duration_sec: float = 0.0
    resolution: str = ""
    size_bytes: int = 0
    qc_passed: bool = False
