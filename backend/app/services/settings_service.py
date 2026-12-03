"""Pengaturan aplikasi yang bisa diubah saat berjalan (disimpan di tabel ``settings``)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.orm import Setting

CATEGORIES = ["llm", "tts", "stt", "image", "video", "music", "sfx", "upscale", "lipsync"]

DEFAULTS: dict[str, Any] = {
    # Mode operasi global: local | free_cloud | hybrid
    "mode": "local",
    # Model (adapter) default per kategori
    "defaults": {
        "llm": "llama_cpp",
        "tts": "supertonic",
        "stt": "whisper",
        "image": "procedural",
        "video": "kenburns",
        "music": "procedural_synth",
        "sfx": "procedural_sfx",
        "upscale": "lanczos",
        "lipsync": "",
    },
    # Preset default untuk mode Free Cloud (dipakai saat mode = free_cloud/hybrid)
    "cloud_defaults": {
        "llm": "gemini",
        "tts": "google_tts",
        "stt": "groq_whisper",
        "image": "pollinations",
        "video": "fal_video",
        "music": "procedural_synth",
        "sfx": "procedural_sfx",
        "upscale": "lanczos",
        "lipsync": "",
    },
    # ID model untuk adapter cloud (bisa diubah pengguna; daftar asli diambil dari API provider)
    "model_ids": {
        "gemini": "",
        "groq": "",
        "openai": "",
        "together": "",
        "cloudflare": "",
        "ollama": "",
        "groq_whisper": "whisper-large-v3",
        "elevenlabs": "JBFqnCBsd6RMkjVDRZzb",
        "google_tts": "id-ID-Wavenet-A",
        "pollinations": "",
        "hf_inference": "black-forest-labs/FLUX.1-schnell",
        "fal_image": "fal-ai/flux/schnell",
        "fal_video": "fal-ai/wan-i2v",
    },
    "cloudflare_account_id": "",
    "ollama_url": "http://127.0.0.1:11434/v1",
    # Render
    "resolution": "1280x720",
    "fps": 24,
    "transition": "fade",
    "transition_sec": 0.5,
    "burn_subtitles": True,
    "music_gain": 0.22,
    "sfx_gain": 0.55,
    # Suara
    "narrator_speaker": 0,
    "narrator_speed": 1.0,
    "tts_lang": "id",
    # Workflow
    "review_each_stage": False,
    "auto_fix": False,
    # Kapasitas resource
    "resources": {"local-llm": 1, "local-audio": 1, "local-gpu": 1, "local-cpu": 2, "api": 4},
}


class SettingsService:
    def __init__(self, session_factory, env: Settings) -> None:
        self._session_factory = session_factory
        self._env = env

    def _db(self, db: Session | None) -> tuple[Session, bool]:
        if db is not None:
            return db, False
        return self._session_factory(), True

    def all(self, db: Session | None = None) -> dict[str, Any]:
        session, owned = self._db(db)
        try:
            values = {row.key: row.value for row in session.query(Setting).all()}
        finally:
            if owned:
                session.close()
        merged: dict[str, Any] = {}
        for key, default in DEFAULTS.items():
            if key in values and values[key] is not None:
                if isinstance(default, dict) and isinstance(values[key], dict):
                    merged[key] = {**default, **values[key]}
                else:
                    merged[key] = values[key]
            else:
                merged[key] = default if not isinstance(default, dict) else dict(default)
        # Nilai dari environment menutupi bawaan untuk mode
        if "mode" not in values:
            merged["mode"] = self._env.mode
        return merged

    def get(self, key: str, default: Any = None, db: Session | None = None) -> Any:
        return self.all(db).get(key, default)

    def set(self, values: dict[str, Any], db: Session | None = None) -> dict[str, Any]:
        session, owned = self._db(db)
        try:
            for key, value in values.items():
                if key not in DEFAULTS:
                    continue
                row = session.get(Setting, key)
                if row is None:
                    session.add(Setting(key=key, value=value))
                else:
                    row.value = value
            session.commit()
        finally:
            if owned:
                session.close()
        return self.all(db)

    def reset(self, db: Session | None = None) -> dict[str, Any]:
        session, owned = self._db(db)
        try:
            session.query(Setting).delete()
            session.commit()
        finally:
            if owned:
                session.close()
        return self.all(db)

    def model_default(self, category: str, mode: str | None = None, db: Session | None = None) -> str:
        values = self.all(db)
        mode = mode or values.get("mode", "local")
        if mode == "free_cloud":
            return values["cloud_defaults"].get(category) or values["defaults"].get(category, "")
        return values["defaults"].get(category, "")

    def model_id(self, adapter_key: str, db: Session | None = None) -> str:
        return self.all(db).get("model_ids", {}).get(adapter_key, "")
