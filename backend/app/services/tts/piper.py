"""Adapter TTS lokal: Piper (VITS). Status: belum teruji."""

from __future__ import annotations

import asyncio
import io
import logging
import wave
from pathlib import Path

import numpy as np
import soundfile as sf

from app.services.tts.base import TTSProvider
from app.services.types import AudioResult, Health, NotAvailable, ProviderError, VoiceInfo

logger = logging.getLogger(__name__)


class PiperProvider(TTSProvider):
    key = "piper"
    name = "Piper (VITS)"

    def voice_dir(self) -> Path:
        return self.ctx.settings.models_dir / "piper"

    def voice_files(self) -> list[Path]:
        directory = self.voice_dir()
        if not directory.exists():
            return []
        return sorted(p for p in directory.glob("*.onnx") if p.is_file())

    def _package_available(self) -> bool:
        try:
            import piper  # noqa: F401

            return True
        except ImportError:
            return False

    async def health(self) -> Health:
        voices = self.voice_files()
        package = self._package_available()
        if not package:
            return Health(ok=False, detail="Paket piper-tts belum dipasang (pip install piper-tts)")
        if not voices:
            return Health(ok=False, detail=f"Tidak ada suara .onnx di {self.voice_dir()}")
        return Health(ok=True, detail=f"{len(voices)} suara tersedia", extra={"voices": [v.stem for v in voices]})

    def voices(self) -> list[VoiceInfo]:
        return [VoiceInfo(id=str(i), name=path.stem) for i, path in enumerate(self.voice_files())]

    async def synthesize(
        self, text: str, *, speaker: int = 0, speed: float = 1.0, lang: str = "id", seed: int | None = None
    ) -> AudioResult:
        if not self._package_available():
            raise NotAvailable("Paket piper-tts belum dipasang (pip install piper-tts).")
        voices = self.voice_files()
        if not voices:
            raise NotAvailable(f"Tidak ada suara Piper di {self.voice_dir()}.")
        voice_path = voices[speaker % len(voices)]
        async with self.ctx.resources.acquire("local-audio"):
            def run():
                from piper import PiperVoice

                voice = PiperVoice.load(str(voice_path))
                buffer = io.BytesIO()
                with wave.open(buffer, "wb") as handle:
                    try:
                        from piper import SynthesisConfig

                        config = SynthesisConfig(length_scale=1.0 / max(speed, 0.1))
                        voice.synthesize_wav(text, handle, syn_config=config)
                    except (ImportError, TypeError):  # pragma: no cover - versi lama
                        voice.synthesize_wav(text, handle)
                buffer.seek(0)
                data, sample_rate = sf.read(buffer, dtype="float32", always_2d=True)
                return data.mean(axis=1), int(sample_rate)

            try:
                samples, sample_rate = await asyncio.to_thread(run)
            except Exception as exc:
                raise ProviderError(f"Piper gagal mensintesis: {exc}") from exc
        return AudioResult(
            samples=np.asarray(samples, dtype=np.float32),
            sample_rate=sample_rate,
            provider=self.key,
            model=voice_path.stem,
            meta={"speaker": speaker, "speed": speed},
        )
