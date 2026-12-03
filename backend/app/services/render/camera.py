"""Animasi kamera dari gambar diam (Ken Burns) — non-AI, murni FFmpeg."""

from __future__ import annotations

from pathlib import Path

from app.schemas.stage_data import CameraMove
from app.services.render.ffmpeg import RenderError, run

# Faktor upscale awal agar gerakan zoompan tidak tersendat (pembulatan piksel).
_PRE_SCALE = 2


def _expressions(move: CameraMove, frames: int) -> tuple[str, str, str]:
    """Kembalikan ekspresi (z, x, y) untuk zoompan."""
    strength = max(0.0, min(0.5, float(move.strength)))
    progress = f"(on/{max(frames - 1, 1)})"
    center_x = "iw/2-(iw/zoom/2)"
    center_y = "ih/2-(ih/zoom/2)"
    direction = move.direction
    if direction == "in":
        return f"1+{strength}*{progress}", center_x, center_y
    if direction == "out":
        return f"1+{strength}*(1-{progress})", center_x, center_y
    if direction == "static" or strength <= 0.0:
        return "1", center_x, center_y
    zoom = f"1+{strength}"
    if direction == "left":
        return zoom, f"(iw-iw/zoom)*{progress}", center_y
    if direction == "right":
        return zoom, f"(iw-iw/zoom)*(1-{progress})", center_y
    if direction == "up":
        return zoom, center_x, f"(ih-ih/zoom)*{progress}"
    if direction == "down":
        return zoom, center_x, f"(ih-ih/zoom)*(1-{progress})"
    return "1", center_x, center_y  # pragma: no cover


def kenburns(
    image: Path | str,
    out: Path | str,
    *,
    duration: float,
    fps: int,
    size: tuple[int, int],
    move: CameraMove | None = None,
    crf: int = 20,
) -> Path:
    """Render klip video dari satu gambar dengan gerak kamera halus."""
    move = move or CameraMove()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    width, height = int(size[0]), int(size[1])
    frames = max(2, int(round(duration * fps)))
    z_expr, x_expr, y_expr = _expressions(move, frames)
    big_w, big_h = width * _PRE_SCALE, height * _PRE_SCALE
    graph = (
        f"scale={big_w}:{big_h}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={big_w}:{big_h},"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={width}x{height}:fps={fps},"
        "format=yuv420p"
    )
    try:
        run(
            [
                "-i", str(image),
                "-vf", graph,
                "-frames:v", frames,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", crf,
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out),
            ]
        )
    except RenderError:
        raise
    return out


def extend_clip(clip: Path | str, out: Path | str, *, target_duration: float) -> Path:
    """Perpanjang klip dengan membekukan frame terakhir sampai ``target_duration``."""
    from app.services.render.ffmpeg import probe

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    info = probe(clip)
    extra = target_duration - info.duration
    if extra <= 0.02:
        return Path(clip)
    run(
        [
            "-i", str(clip),
            "-vf", f"tpad=stop_mode=clone:stop_duration={extra:.3f}",
            "-t", f"{target_duration:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart",
            str(out),
        ]
    )
    return out
