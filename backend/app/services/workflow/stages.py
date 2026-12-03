"""Definisi 13 tahap workflow dan dependensinya."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StageDef:
    key: str
    name: str
    order: int
    agent: str | None
    description: str = ""


STAGES: list[StageDef] = [
    StageDef("create_project", "Buat Proyek", 1, None, "Proyek dibuat oleh pengguna."),
    StageDef("idea", "Ide", 2, None, "Ide, genre, dan audiens dimasukkan pengguna."),
    StageDef("research", "Riset", 3, "story_researcher", "Konsep, logline, daya tarik, tone."),
    StageDef("script", "Naskah", 4, "script_writer", "Cerita lengkap, narasi, dialog, pembagian scene."),
    StageDef("storyboard", "Storyboard", 5, "storyboard_director", "Komposisi, sudut kamera, gerak, suasana."),
    StageDef("characters", "Karakter", 6, "character_designer", "Ciri visual, token konsistensi, gambar referensi."),
    StageDef("images", "Gambar", 7, "image_generator", "Satu gambar per scene."),
    StageDef("animation", "Animasi", 8, "animation_director", "Gambar menjadi klip video per scene."),
    StageDef("voice", "Suara", 9, "voice_director", "Narator dan dialog karakter (TTS)."),
    StageDef("audio", "Audio", 10, "sound_designer", "SFX, ambience, musik latar."),
    StageDef("edit", "Edit", 11, "video_editor", "Gabung scene, sinkron audio, subtitle, transisi."),
    StageDef("qc", "QC", 12, "quality_control", "Periksa hasil tiap tahap dan minta regenerasi."),
    StageDef("final", "Video Final", 13, None, "Video final yang lolos QC."),
]

DEPENDENCIES: dict[str, list[str]] = {
    "create_project": [],
    "idea": ["create_project"],
    "research": ["idea"],
    "script": ["research"],
    "storyboard": ["script"],
    "characters": ["storyboard"],
    "images": ["characters"],
    "animation": ["images"],
    "voice": ["animation"],
    "audio": ["animation"],
    "edit": ["voice", "audio"],
    "qc": ["edit"],
    "final": ["qc"],
}

# Tahap yang diisi langsung oleh pengguna (tidak dijalankan agent).
USER_STAGES = {"create_project", "idea"}

_BY_KEY = {stage.key: stage for stage in STAGES}
_ORDER = {stage.key: stage.order for stage in STAGES}


def stage_keys() -> list[str]:
    return [stage.key for stage in STAGES]


def stage_def(key: str) -> StageDef:
    return _BY_KEY[key]


def order_of(key: str) -> int:
    return _ORDER[key]


def stage_range(from_stage: str | None, to_stage: str | None) -> list[str]:
    """Daftar tahap dari ``from_stage`` sampai ``to_stage`` (inklusif)."""
    start = _ORDER[from_stage] if from_stage else 1
    end = _ORDER[to_stage] if to_stage else len(STAGES)
    return [stage.key for stage in STAGES if start <= stage.order <= end]


def downstream(key: str) -> list[str]:
    """Semua tahap setelah ``key`` dalam urutan pipeline."""
    return [stage.key for stage in STAGES if stage.order > _ORDER[key]]


def sort_stage_keys(keys: set[str] | list[str]) -> list[str]:
    return sorted(set(keys), key=lambda key: _ORDER[key])


def agent_stage(agent_key: str) -> str | None:
    for stage in STAGES:
        if stage.agent == agent_key:
            return stage.key
    return None
