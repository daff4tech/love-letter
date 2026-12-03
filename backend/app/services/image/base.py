"""Antarmuka internal image generation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.services.types import Health, ImageResult


class ImageProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "image"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        *,
        out_path: Path,
        negative_prompt: str = "",
        references: list[Path] | None = None,
        size: tuple[int, int] = (1280, 720),
        seed: int | None = None,
        title: str = "",
    ) -> ImageResult:
        ...

    async def close(self) -> None:  # pragma: no cover
        return None
