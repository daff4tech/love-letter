"""Antarmuka internal TTS."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.services.types import AudioResult, Health, VoiceInfo


class TTSProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "tts"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def synthesize(
        self, text: str, *, speaker: int = 0, speed: float = 1.0, lang: str = "id", seed: int | None = None
    ) -> AudioResult:
        ...

    def voices(self) -> list[VoiceInfo]:
        return []

    async def close(self) -> None:  # pragma: no cover
        return None

    @staticmethod
    def _now_ms() -> float:
        import time

        return time.perf_counter() * 1000.0
