"""Pembuatan berkas subtitle (SRT dan ASS) dari baris teks berpenanda waktu."""

from __future__ import annotations

import textwrap
from dataclasses import dataclass

MAX_CHARS_PER_LINE = 42
MAX_LINES = 2


@dataclass(slots=True)
class TimedLine:
    start: float
    end: float
    text: str


def wrap(text: str, width: int = MAX_CHARS_PER_LINE, max_lines: int = MAX_LINES) -> str:
    """Bungkus teks menjadi paling banyak ``max_lines`` baris."""
    clean = " ".join((text or "").split())
    if not clean:
        return ""
    lines = textwrap.wrap(clean, width=width) or [clean]
    if len(lines) > max_lines:
        head = lines[: max_lines - 1]
        tail = " ".join(lines[max_lines - 1 :])
        head.append(textwrap.shorten(tail, width=width, placeholder="…"))
        lines = head
    return "\n".join(lines)


def _srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hours, rem = divmod(cs_total, 360_000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours:d}:{minutes:02d}:{secs:02d}.{cs:02d}"


def build_srt(lines: list[TimedLine]) -> str:
    blocks: list[str] = []
    for index, line in enumerate(lines, start=1):
        text = wrap(line.text)
        if not text:
            continue
        blocks.append(f"{index}\n{_srt_time(line.start)} --> {_srt_time(line.end)}\n{text}\n")
    return "\n".join(blocks)


def _ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def build_ass(
    lines: list[TimedLine],
    *,
    width: int = 1280,
    height: int = 720,
    font: str = "DejaVu Sans",
    font_size: int | None = None,
) -> str:
    size = font_size or max(18, int(round(height * 0.05)))
    margin_v = max(16, int(round(height * 0.06)))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2,1,2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    for line in lines:
        text = wrap(line.text)
        if not text:
            continue
        events.append(
            f"Dialogue: 0,{_ass_time(line.start)},{_ass_time(line.end)},Default,,0,0,0,,{_ass_escape(text)}"
        )
    return header + "\n".join(events) + "\n"
