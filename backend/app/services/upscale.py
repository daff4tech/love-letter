"""Antarmuka upscaling dan adapter Lanczos (FFmpeg, bukan AI)."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.services.types import Health, ImageResult, ProviderError


class UpscaleProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "upscale"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def upscale(self, src: Path, out: Path, *, scale: int = 2) -> ImageResult:
        ...

    async def close(self) -> None:  # pragma: no cover
        return None


class LanczosUpscale(UpscaleProvider):
    key = "lanczos"
    name = "Lanczos (FFmpeg, bukan AI)"

    async def health(self) -> Health:
        from app.core.ffmpeg import FFmpegNotFound, get_ffmpeg

        try:
            get_ffmpeg()
        except FFmpegNotFound as exc:  # pragma: no cover
            return Health(ok=False, detail=str(exc))
        return Health(ok=True, detail="Selalu tersedia (interpolasi Lanczos, bukan AI)", extra={"ai": False})

    async def upscale(self, src: Path, out: Path, *, scale: int = 2) -> ImageResult:
        from PIL import Image

        from app.services.render.ffmpeg import run

        src, out = Path(src), Path(out)
        if not src.is_file():
            raise ProviderError(f"Gambar sumber tidak ditemukan: {src}")
        scale = max(1, min(4, int(scale)))
        out.parent.mkdir(parents=True, exist_ok=True)
        async with self.ctx.resources.acquire("local-cpu"):
            await asyncio.to_thread(
                run,
                ["-i", str(src), "-vf", f"scale=iw*{scale}:ih*{scale}:flags=lanczos", "-frames:v", "1", str(out)],
            )
        with Image.open(out) as image:
            width, height = image.size
        return ImageResult(
            path=out, width=width, height=height, provider=self.key, model="lanczos",
            meta={"ai": False, "scale": scale},
        )
