"""Adapter TTS lokal: Kokoro-82M melalui sherpa-onnx. Status: belum teruji."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import numpy as np

from app.services.tts.base import TTSProvider
from app.services.types import AudioResult, Health, NotAvailable, ProviderError, VoiceInfo

logger = logging.getLogger(__name__)


class KokoroProvider(TTSProvider):
    key = "kokoro"
    name = "Kokoro-82M (sherpa-onnx)"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._tts = None
        self._lock = asyncio.Lock()
        self._speakers = 0

    def model_dir(self) -> Path:
        return self.ctx.settings.models_dir / "kokoro-multi-lang-v1_0"

    def _files(self) -> dict[str, Path]:
        directory = self.model_dir()
        return {
            "model": directory / "model.onnx",
            "voices": directory / "voices.bin",
            "tokens": directory / "tokens.txt",
            "data_dir": directory / "espeak-ng-data",
            "dict_dir": directory / "dict",
            "lexicon": directory / "lexicon-us-en.txt",
        }

    async def health(self) -> Health:
        files = self._files()
        missing = [name for name, path in files.items() if not path.exists()]
        if missing:
            return Health(ok=False, detail=f"Berkas model belum ada di {self.model_dir()} (kurang: {', '.join(missing)})")
        return Health(ok=True, detail=f"Model siap di {self.model_dir()}", extra={"loaded": self._tts is not None})

    def voices(self) -> list[VoiceInfo]:
        count = self._speakers or 0
        return [VoiceInfo(id=str(i), name=f"Speaker {i}", lang="en") for i in range(count)]

    async def _ensure(self):
        if self._tts is not None:
            return self._tts
        async with self._lock:
            if self._tts is not None:
                return self._tts
            files = self._files()
            missing = [name for name, path in files.items() if not path.exists()]
            if missing:
                raise NotAvailable(f"Berkas model Kokoro kurang: {', '.join(missing)}")
            import sherpa_onnx

            def build():
                config = sherpa_onnx.OfflineTtsConfig(
                    model=sherpa_onnx.OfflineTtsModelConfig(
                        kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                            model=str(files["model"]),
                            voices=str(files["voices"]),
                            tokens=str(files["tokens"]),
                            lexicon=str(files["lexicon"]),
                            data_dir=str(files["data_dir"]),
                            dict_dir=str(files["dict_dir"]),
                        ),
                        num_threads=self.ctx.settings.llm_threads,
                        debug=False,
                        provider="cpu",
                    ),
                    max_num_sentences=1,
                )
                if not config.validate():
                    raise NotAvailable("Konfigurasi sherpa-onnx Kokoro tidak valid.")
                return sherpa_onnx.OfflineTts(config)

            try:
                self._tts = await asyncio.to_thread(build)
            except NotAvailable:
                raise
            except Exception as exc:  # pragma: no cover
                raise NotAvailable(f"Gagal memuat Kokoro: {exc}") from exc
            self._speakers = int(self._tts.num_speakers)
            return self._tts

    async def synthesize(
        self, text: str, *, speaker: int = 0, speed: float = 1.0, lang: str = "id", seed: int | None = None
    ) -> AudioResult:
        async with self.ctx.resources.acquire("local-audio"):
            tts = await self._ensure()

            def run():
                audio = tts.generate(text, sid=int(speaker), speed=float(speed))
                return np.asarray(audio.samples, dtype=np.float32), int(audio.sample_rate)

            try:
                samples, sample_rate = await asyncio.to_thread(run)
            except Exception as exc:
                raise ProviderError(f"Kokoro gagal mensintesis: {exc}") from exc
        return AudioResult(
            samples=samples, sample_rate=sample_rate, provider=self.key, model="kokoro-multi-lang-v1_0",
            meta={"speaker": speaker, "speed": speed, "lang": lang},
        )
