"""Dasar agent: konteks eksekusi, pencatatan log, dan kontrak ``execute``."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.core.events import bus
from app.models.orm import AgentLog, AgentRun, Job, Project, Scene
from app.services.project_service import latest_data, ordered_scenes, save_version
from app.services.workflow.stages import STAGES

_INDONESIAN_WORDS = {
    "yang", "dan", "di", "ke", "dari", "untuk", "dengan", "pada", "adalah", "ini", "itu", "akan",
    "tidak", "sebuah", "seekor", "kucing", "anak", "kota", "hujan", "malam", "hari", "dia", "mereka",
    "kita", "saya", "kamu", "cerita", "tentang", "dalam", "seorang", "pergi", "pulang", "mencari",
}
_ENGLISH_WORDS = {
    "the", "and", "of", "to", "in", "is", "it", "that", "for", "with", "on", "as", "at", "by", "an",
    "be", "this", "from", "or", "are", "was", "were", "have", "has", "not", "but", "they", "you",
    "story", "about", "cat", "city", "rain", "night", "day", "he", "she", "we", "find", "go",
}


def detect_language(text: str) -> str:
    """Deteksi sederhana bahasa ide: ``id`` atau ``en``."""
    words = re.findall(r"[a-zA-Z']+", (text or "").lower())
    if not words:
        return "id"
    id_hits = sum(1 for word in words if word in _INDONESIAN_WORDS)
    en_hits = sum(1 for word in words if word in _ENGLISH_WORDS)
    if en_hits > id_hits * 1.5 and en_hits >= 2:
        return "en"
    return "id"


@dataclass
class AgentRunContext:
    ctx: Any
    db: Session
    project: Project
    run: AgentRun
    settings: dict[str, Any]
    job: Job | None = None

    # --- pencatatan -------------------------------------------------------

    def log(self, message: str, level: str = "info") -> None:
        message = str(message)
        entry = AgentLog(
            agent_run_id=self.run.id, project_id=self.project.id, level=level, message=message[:4000]
        )
        self.db.add(entry)
        self.db.commit()
        bus.publish(
            "agent.log",
            {"run_id": self.run.id, "agent": self.run.agent_key, "agent_name": self.run.agent_name,
             "stage": self.run.stage_key, "level": level, "message": message},
            self.project.id,
        )

    @property
    def cancelled(self) -> bool:
        engine = getattr(self.ctx, "engine", None)
        return bool(engine and engine.is_cancelled(self.project.id))

    # --- akses data -------------------------------------------------------

    def data(self, stage_key: str) -> dict[str, Any]:
        return latest_data(self.db, self.project.id, stage_key)

    def scenes(self) -> list[Scene]:
        return ordered_scenes(self.db, self.project.id)

    async def provider(self, category: str, key: str | None = None):
        return await self.ctx.registry.resolve(category, key)

    # --- pengaturan ---------------------------------------------------------

    def language_code(self) -> str:
        language = (self.project.language or "auto").lower()
        if language in {"id", "indonesia", "bahasa indonesia"}:
            return "id"
        if language in {"en", "english", "inggris"}:
            return "en"
        return detect_language(self.project.idea or self.project.description or "")

    def language_name(self) -> str:
        return "Bahasa Indonesia" if self.language_code() == "id" else "English"

    def resolution(self) -> tuple[int, int]:
        raw = str(self.settings.get("resolution", "1280x720"))
        try:
            width, height = raw.lower().split("x")
            return max(320, int(width)), max(240, int(height))
        except (ValueError, TypeError):  # pragma: no cover
            return 1280, 720

    def fps(self) -> int:
        try:
            return max(12, min(60, int(self.settings.get("fps", 24))))
        except (TypeError, ValueError):  # pragma: no cover
            return 24


class Agent(ABC):
    key: str = ""
    name: str = ""
    role: str = ""
    description: str = ""

    @property
    def stage(self) -> str:
        for definition in STAGES:
            if definition.agent == self.key:
                return definition.key
        raise KeyError(self.key)  # pragma: no cover

    @abstractmethod
    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        """Jalankan tahap penuh dan kembalikan data tahap (akan disimpan sebagai versi)."""

    async def run_scene(self, arc: AgentRunContext, scene: Scene, overrides: dict[str, Any]) -> dict[str, Any]:
        """Jalankan ulang hanya untuk satu scene (regenerasi)."""
        raise NotImplementedError(f"Agent {self.key} tidak mendukung regenerasi per scene.")

    def save(self, arc: AgentRunContext, data: dict[str, Any], note: str) -> None:
        save_version(
            arc.db,
            arc.project.id,
            self.stage,
            data,
            note=note,
            created_by="agent",
            agent_run_id=arc.run.id,
        )
