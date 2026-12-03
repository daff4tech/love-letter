"""Pembungkus FFmpeg: menjalankan perintah, probing media, pengecekan filter.

``ffprobe`` tidak tersedia sebagai biner terpisah (biner statis dari
``imageio-ffmpeg`` hanya menyertakan ``ffmpeg``), sehingga informasi media
dibaca dari keluaran ``ffmpeg -i``.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.ffmpeg import get_ffmpeg


class RenderError(RuntimeError):
    """FFmpeg gagal menjalankan perintah."""


def run(
    args: list[Any],
    *,
    timeout: float = 900.0,
    binary_input: bytes | None = None,
    quiet: bool = True,
) -> subprocess.CompletedProcess:
    """Jalankan FFmpeg. ``quiet=False`` mempertahankan log info (untuk blackdetect dsb.)."""
    command = [get_ffmpeg(), "-hide_banner", "-nostdin", "-y"]
    if quiet:
        command += ["-loglevel", "error"]
    command += [str(arg) for arg in args]
    try:
        result = subprocess.run(command, input=binary_input, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"FFmpeg melewati batas waktu {timeout:.0f} detik.") from exc
    except OSError as exc:  # pragma: no cover
        raise RenderError(f"Tidak dapat menjalankan FFmpeg: {exc}") from exc
    if result.returncode != 0:
        tail = result.stderr.decode(errors="replace")[-1500:]
        raise RenderError(f"FFmpeg gagal (kode {result.returncode}): {tail}")
    return result


def run_logged(args: list[Any], *, timeout: float = 900.0) -> str:
    """Jalankan FFmpeg tanpa keluaran file dan kembalikan stderr (untuk filter analisis)."""
    command = [get_ffmpeg(), "-hide_banner", "-nostdin", "-y"] + [str(arg) for arg in args]
    try:
        result = subprocess.run(command, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"FFmpeg melewati batas waktu {timeout:.0f} detik.") from exc
    return result.stderr.decode(errors="replace")


@dataclass(slots=True)
class MediaInfo:
    path: str
    size_bytes: int
    duration: float
    has_video: bool
    has_audio: bool
    width: int = 0
    height: int = 0
    fps: float = 0.0
    vcodec: str = ""
    acodec: str = ""
    sample_rate: int = 0
    channels: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_DURATION = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_VIDEO = re.compile(r"Stream #\d+:\d+[^\n]*?Video:\s*([A-Za-z0-9_]+)[^\n]*?,\s*(\d{2,5})x(\d{2,5})")
_FPS = re.compile(r"(\d+(?:\.\d+)?)\s*fps")
_AUDIO = re.compile(r"Stream #\d+:\d+[^\n]*?Audio:\s*([A-Za-z0-9_]+)[^\n]*?,\s*(\d+)\s*Hz,\s*([a-z]+)")
_CHANNEL_NAMES = {"mono": 1, "stereo": 2, "quad": 4, "5.1": 6, "7.1": 8}
_FILTER_LINE = re.compile(r"^\s*\S+\s+(\S+)\s+\S*->\S*")


def probe(path: Path | str) -> MediaInfo:
    """Baca informasi media. Melempar ``RenderError`` bila berkas tidak bisa dibaca."""
    path = Path(path)
    if not path.is_file():
        raise RenderError(f"Berkas tidak ditemukan: {path}")
    try:
        result = subprocess.run(
            [get_ffmpeg(), "-hide_banner", "-nostdin", "-i", str(path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise RenderError(f"Gagal membaca {path.name}: {exc}") from exc
    text = result.stderr or ""
    if "Invalid data found" in text or "No such file" in text:
        raise RenderError(f"Berkas media rusak atau tidak dikenali: {path.name}")
    duration = 0.0
    match = _DURATION.search(text)
    if match:
        duration = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))
    info = MediaInfo(
        path=str(path),
        size_bytes=path.stat().st_size,
        duration=round(duration, 3),
        has_video=False,
        has_audio=False,
    )
    video = _VIDEO.search(text)
    if video:
        info.has_video = True
        info.vcodec = video.group(1)
        info.width = int(video.group(2))
        info.height = int(video.group(3))
        line = text[video.start() : text.find("\n", video.start())]
        fps = _FPS.search(line)
        info.fps = float(fps.group(1)) if fps else 0.0
    audio = _AUDIO.search(text)
    if audio:
        info.has_audio = True
        info.acodec = audio.group(1)
        info.sample_rate = int(audio.group(2))
        info.channels = _CHANNEL_NAMES.get(audio.group(3), 0)
    if not info.has_video and not info.has_audio:
        raise RenderError(f"Tidak ada stream media yang dikenali pada {path.name}")
    return info


@lru_cache(maxsize=1)
def _filters() -> set[str]:
    try:
        result = subprocess.run(
            [get_ffmpeg(), "-hide_banner", "-filters"], capture_output=True, text=True, timeout=30
        )
    except (subprocess.TimeoutExpired, OSError):  # pragma: no cover
        return set()
    names: set[str] = set()
    # Baris filter: " .. zoompan   V->V   Apply Zoom & Pan effect."
    for line in result.stdout.splitlines():
        match = _FILTER_LINE.match(line)
        if match:
            names.add(match.group(1))
    return names


def has_filter(name: str) -> bool:
    return name in _filters()


def filter_path(path: Path | str) -> str:
    """Escape path untuk dipakai di dalam filtergraph (tanpa tanda kutip)."""
    text = str(path)
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace(",", "\\,")


def system_fonts_dir() -> Path | None:
    for candidate in ("/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts")):
        path = Path(candidate)
        if path.is_dir():
            return path
    return None
