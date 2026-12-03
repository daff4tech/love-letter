"""Adapter animasi prosedural: gerak kamera dari gambar diam. **Bukan AI.**"""

from __future__ import annotations

import asyncio
from pathlib import Path

from app.schemas.stage_data import CameraMove
from app.services.render.camera import kenburns as render_kenburns
from app.services.render.ffmpeg import has_filter, probe
from app.services.types import Health, NotAvailable, ProviderError, VideoResult
from app.services.video.base import VideoProvider


class KenBurnsProvider(VideoProvider):
    key = "kenburns"
    name = "Gerak Kamera Prosedural (bukan AI)"

    async def health(self) -> Health:
        from app.core.ffmpeg import FFmpegNotFound, get_ffmpeg

        try:
            get_ffmpeg()
        except FFmpegNotFound as exc:  # pragma: no cover
            return Health(ok=False, detail=str(exc))
        if not has_filter("zoompan"):  # pragma: no cover
            return Health(ok=False, detail="FFmpeg tidak memiliki filter zoompan")
        return Health(ok=True, detail="Selalu tersedia (FFmpeg zoompan, bukan AI)", extra={"ai": False})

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
        image = Path(image)
        if not image.is_file():
            raise ProviderError(f"Gambar sumber tidak ditemukan: {image}")
        camera = camera or CameraMove()
        async with self.ctx.resources.acquire("local-cpu"):
            try:
                await asyncio.to_thread(
                    render_kenburns,
                    image,
                    out_path,
                    duration=float(duration),
                    fps=int(fps),
                    size=(int(size[0]), int(size[1])),
                    move=camera,
                )
            except NotAvailable:  # pragma: no cover
                raise
            except Exception as exc:
                raise ProviderError(f"Gagal membuat animasi kamera: {exc}") from exc
            info = await asyncio.to_thread(probe, out_path)
        return VideoResult(
            path=Path(out_path),
            duration=info.duration,
            fps=int(fps),
            width=info.width,
            height=info.height,
            provider=self.key,
            model="ffmpeg-zoompan",
            meta={
                "ai": False,
                "direction": camera.direction,
                "strength": camera.strength,
                "animation_prompt": prompt,
            },
        )
