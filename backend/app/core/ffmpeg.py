"""Lokasi biner FFmpeg."""

from __future__ import annotations

import os
import shutil
import subprocess
from functools import lru_cache

from .config import get_settings


class FFmpegNotFound(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_ffmpeg() -> str:
    settings = get_settings()
    candidates = [settings.ffmpeg, os.environ.get("FFMPEG_BINARY"), shutil.which("ffmpeg")]
    for candidate in candidates:
        if candidate and (os.path.isfile(candidate) or shutil.which(candidate)):
            return str(candidate)
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # pragma: no cover
        raise FFmpegNotFound(
            "FFmpeg tidak ditemukan. Pasang `pip install imageio-ffmpeg` atau atur D4AI_FFMPEG."
        ) from exc


def reset_ffmpeg_cache() -> None:
    get_ffmpeg.cache_clear()


def ffmpeg_version() -> str:
    try:
        result = subprocess.run(
            [get_ffmpeg(), "-hide_banner", "-version"], capture_output=True, text=True, timeout=20
        )
        first = (result.stdout or "").splitlines()
        return first[0] if first else ""
    except Exception as exc:  # pragma: no cover
        return f"tidak tersedia: {exc}"
