"""Antarmuka musik dan SFX beserta adapter prosedural (DSP, **bukan AI**)."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.services.audio.utils import SAMPLE_RATE, write_audio
from app.services.types import AudioResult, Health, ProviderError


class MusicProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "music"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def generate(self, mood: str, duration: float, out: Path, *, seed: int | None = None) -> AudioResult:
        ...

    async def close(self) -> None:  # pragma: no cover
        return None


class SFXProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "sfx"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def generate(self, cues: list[str], duration: float, out: Path, *, seed: int | None = None) -> AudioResult:
        ...

    async def close(self) -> None:  # pragma: no cover
        return None


class ProceduralMusic(MusicProvider):
    key = "procedural_synth"
    name = "Synth Prosedural (bukan AI)"

    async def health(self) -> Health:
        return Health(ok=True, detail="Selalu tersedia (sintesis numpy, bukan AI)", extra={"ai": False})

    async def generate(self, mood: str, duration: float, out: Path, *, seed: int | None = None) -> AudioResult:
        from app.services.audio.music import generate_music

        async with self.ctx.resources.acquire("local-audio"):
            samples, meta = await asyncio.to_thread(generate_music, mood, float(duration), seed)
        write_audio(out, samples, SAMPLE_RATE)
        return AudioResult(
            samples=samples, sample_rate=SAMPLE_RATE, provider=self.key, model="numpy-synth",
            meta={**meta, "ai": False},
        )


class ProceduralSFX(SFXProvider):
    key = "procedural_sfx"
    name = "Synth SFX Prosedural (bukan AI)"

    async def health(self) -> Health:
        return Health(ok=True, detail="Selalu tersedia (DSP numpy, bukan AI)", extra={"ai": False})

    async def generate(self, cues: list[str], duration: float, out: Path, *, seed: int | None = None) -> AudioResult:
        from app.services.audio.sfx import generate_bed

        if not cues:
            raise ProviderError("Tidak ada cue SFX.")
        async with self.ctx.resources.acquire("local-audio"):
            samples, metas = await asyncio.to_thread(generate_bed, list(cues), float(duration), seed)
        write_audio(out, samples, SAMPLE_RATE)
        return AudioResult(
            samples=samples, sample_rate=SAMPLE_RATE, provider=self.key, model="numpy-dsp",
            meta={"cues": metas, "ai": False},
        )
