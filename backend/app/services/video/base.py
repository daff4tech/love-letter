"""Antarmuka internal video generation (I2V/T2V dan animasi kamera)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.schemas.stage_data import CameraMove
from app.services.types import Health, VideoResult


class VideoProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "video"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def animate(
        self,
        image: Path,
        *,
        out_path: Path,
        prompt: str = "",
        duration: float = 5.0,
        fps: int = 24,
        size: tuple[int, int] = (1280, 720),
        camera: CameraMove | None = None,
        seed: int | None = None,
    ) -> VideoResult:
        ...

    async def close(self) -> None:  # pragma: no cover
        return None
