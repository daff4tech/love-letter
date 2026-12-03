"""Penyusunan video final: transisi antar klip, subtitle, dan audio."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.services.render.ffmpeg import RenderError, filter_path, probe, run, system_fonts_dir

# Nama transisi UI → nama transisi xfade FFmpeg.
XFADE = {
    "fade": "fade",
    "dissolve": "dissolve",
    "wipeleft": "wipeleft",
    "wiperight": "wiperight",
    "slideup": "slideup",
    "slidedown": "slidedown",
}


def timeline(durations: list[float], transition_sec: float) -> tuple[list[float], float]:
    """Hitung waktu mulai tiap klip dan durasi total setelah transisi.

    Dengan transisi, klip ke-i mulai pada ``sum(d_j) - i * t``; total durasi
    berkurang ``(n - 1) * t``.
    """
    starts: list[float] = []
    cursor = 0.0
    for index, duration in enumerate(durations):
        starts.append(round(cursor, 3))
        cursor += duration - (transition_sec if index < len(durations) - 1 else 0.0)
    return starts, round(max(cursor, 0.0), 3)


def render_final(
    *,
    clips: list[Path],
    durations: list[float],
    audio: Path,
    out: Path,
    fps: int,
    size: tuple[int, int],
    transition: str = "fade",
    transition_sec: float = 0.5,
    ass: Path | None = None,
    crf: int = 20,
    preset: str = "medium",
) -> dict[str, Any]:
    """Gabungkan klip + audio (+ subtitle bakar) menjadi MP4 H.264/AAC."""
    if not clips:
        raise RenderError("Tidak ada klip untuk dirender.")
    if len(clips) != len(durations):
        raise RenderError("Jumlah klip dan durasi tidak sama.")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    width, height = int(size[0]), int(size[1])
    count = len(clips)
    overlap = 0.0
    if transition != "cut" and count > 1:
        overlap = max(0.0, min(float(transition_sec), min(durations) * 0.4))

    args: list[Any] = []
    for clip in clips:
        args += ["-i", str(clip)]
    args += ["-i", str(audio)]

    graph: list[str] = []
    labels: list[str] = []
    for index in range(count):
        graph.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{index}]"
        )
        labels.append(f"[v{index}]")

    if overlap > 0.0:
        name = XFADE.get(transition, "fade")
        previous = labels[0]
        merged = durations[0]
        for index in range(1, count):
            offset = merged - overlap
            target = f"[x{index}]"
            graph.append(
                f"{previous}{labels[index]}xfade=transition={name}:"
                f"duration={overlap:.3f}:offset={offset:.3f}{target}"
            )
            merged = merged + durations[index] - overlap
            previous = target
        last = previous
        total = merged
    elif count > 1:
        graph.append("".join(labels) + f"concat=n={count}:v=1:a=0[vcat]")
        last = "[vcat]"
        total = sum(durations)
    else:
        last = labels[0]
        total = durations[0]

    if ass is not None:
        fonts = system_fonts_dir()
        fonts_dir = f":fontsdir='{filter_path(fonts)}'" if fonts else ""
        graph.append(f"{last}subtitles=filename='{filter_path(ass)}'{fonts_dir},format=yuv420p[vout]")
        last = "[vout]"

    args += [
        "-filter_complex", ";".join(graph),
        "-map", last,
        "-map", f"{count}:a",
        "-c:v", "libx264", "-preset", preset, "-crf", crf, "-pix_fmt", "yuv420p", "-r", fps,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{total:.3f}",
        "-movflags", "+faststart",
        str(out),
    ]
    run(args, timeout=1800.0)
    info = probe(out)
    return {
        "path": str(out),
        "duration": info.duration,
        "width": info.width,
        "height": info.height,
        "fps": info.fps,
        "size_bytes": info.size_bytes,
        "transition": transition if overlap > 0 else "cut",
        "transition_sec": round(overlap, 3),
    }
