"""Antarmuka internal STT."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import numpy as np

from app.services.types import Health, STTResult


class STTProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "stt"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def transcribe(
        self,
        audio: Path | str | np.ndarray,
        *,
        lang: str | None = None,
        word_timestamps: bool = True,
        sample_rate: int = 16000,
    ) -> STTResult:
        ...

    async def close(self) -> None:  # pragma: no cover
        return None

    @staticmethod
    def _now_ms() -> float:
        import time

        return time.perf_counter() * 1000.0
