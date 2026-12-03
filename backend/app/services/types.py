"""Tipe bersama untuk semua adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


class ProviderError(RuntimeError):
    """Kesalahan umum pada adapter."""


class NotAvailable(ProviderError):
    """Adapter tidak bisa dipakai (model belum terpasang, binary tidak ada, dsb.)."""


class NeedsUserInput(ProviderError):
    """Adapter butuh tindakan pengguna (mis. API key) sebelum bisa lanjut."""


@dataclass(slots=True)
class Health:
    ok: bool
    detail: str = ""
    latency_ms: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "detail": self.detail, "latency_ms": self.latency_ms, **self.extra}


@dataclass(slots=True)
class LLMResult:
    text: str
    provider: str
    model: str
    latency_ms: float
    usage: dict[str, Any] = field(default_factory=dict)
    attempts: int = 1
    parsed: Any | None = None


@dataclass(slots=True)
class AudioResult:
    samples: np.ndarray  # float32 mono
    sample_rate: int
    provider: str
    model: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def duration(self) -> float:
        return float(len(self.samples)) / float(self.sample_rate or 1)


@dataclass(slots=True)
class ImageResult:
    path: Path
    width: int
    height: int
    provider: str
    model: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class VideoResult:
    path: Path
    duration: float
    fps: int
    width: int
    height: int
    provider: str
    model: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TranscriptWord:
    word: str
    start: float
    end: float


@dataclass(slots=True)
class TranscriptSegment:
    text: str
    start: float
    end: float


@dataclass(slots=True)
class STTResult:
    text: str
    language: str
    duration: float
    segments: list[TranscriptSegment] = field(default_factory=list)
    words: list[TranscriptWord] = field(default_factory=list)
    provider: str = ""
    model: str = ""


@dataclass(slots=True)
class VoiceInfo:
    id: str
    name: str
    lang: str = ""
    gender: str = ""
