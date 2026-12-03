"""Adapter TTS lokal: Supertonic 3 melalui sherpa-onnx."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import numpy as np

from app.services.tts.base import TTSProvider
from app.services.types import AudioResult, Health, NotAvailable, ProviderError, VoiceInfo

logger = logging.getLogger(__name__)

REQUIRED_FILES = [
    "duration_predictor.onnx",
    "text_encoder.onnx",
    "vector_estimator.onnx",
    "vocoder.onnx",
    "tts.json",
    "unicode_indexer.bin",
    "voice.bin",
]

# Bahasa yang didukung model (sesuai dokumentasi sherpa-onnx untuk Supertonic 3).
LANGUAGES = [
    "ar", "bg", "cs", "da", "de", "el", "en", "es", "et", "fi", "fr", "hi", "hr", "hu", "id", "it",
    "ja", "ko", "lt", "lv", "nl", "pl", "pt", "ro", "ru", "sk", "sl", "sv", "tr", "uk", "vi",
]


class SupertonicProvider(TTSProvider):
    key = "supertonic"
    name = "Supertonic 3 (sherpa-onnx)"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._tts = None
        self._lock = asyncio.Lock()
        self._sample_rate = 0
        self._speakers = 0

    def model_dir(self) -> Path:
        return self.ctx.settings.models_dir / "supertonic-3"

    def missing_files(self) -> list[str]:
        directory = self.model_dir()
        return [name for name in REQUIRED_FILES if not (directory / name).is_file()]

    async def _ensure(self):
        if self._tts is not None:
            return self._tts
        async with self._lock:
            if self._tts is not None:
                return self._tts
            missing = self.missing_files()
            if missing:
                raise NotAvailable(
                    f"Berkas model Supertonic belum lengkap di {self.model_dir()} (kurang: {', '.join(missing)}). "
                    "Jalankan scripts/setup_models.py."
                )
            try:
                import sherpa_onnx
            except ImportError as exc:  # pragma: no cover
                raise NotAvailable("Paket sherpa-onnx belum dipasang (pip install sherpa-onnx).") from exc
            directory = self.model_dir()

            def build():
                config = sherpa_onnx.OfflineTtsConfig(
                    model=sherpa_onnx.OfflineTtsModelConfig(
                        supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
                            duration_predictor=str(directory / "duration_predictor.onnx"),
                            text_encoder=str(directory / "text_encoder.onnx"),
                            vector_estimator=str(directory / "vector_estimator.onnx"),
                            vocoder=str(directory / "vocoder.onnx"),
                            tts_json=str(directory / "tts.json"),
                            unicode_indexer=str(directory / "unicode_indexer.bin"),
                            voice_style=str(directory / "voice.bin"),
                        ),
                        num_threads=self.ctx.settings.llm_threads,
                        debug=False,
                        provider="cpu",
                    ),
                    max_num_sentences=1,
                )
                if not config.validate():
                    raise NotAvailable("Konfigurasi sherpa-onnx Supertonic tidak valid.")
                return sherpa_onnx.OfflineTts(config)

            try:
                tts = await asyncio.to_thread(build)
            except NotAvailable:
                raise
            except Exception as exc:  # pragma: no cover
                raise NotAvailable(f"Gagal memuat model Supertonic: {exc}") from exc
            self._tts = tts
            self._sample_rate = int(tts.sample_rate)
            self._speakers = int(tts.num_speakers)
            logger.info("Supertonic dimuat: %d Hz, %d speaker", self._sample_rate, self._speakers)
            return tts

    async def unload(self) -> None:
        self._tts = None

    async def health(self) -> Health:
        missing = self.missing_files()
        if missing:
            return Health(
                ok=False,
                detail=f"Berkas model belum lengkap di {self.model_dir()} (kurang: {', '.join(missing)})",
                extra={"loaded": False},
            )
        try:
            import sherpa_onnx  # noqa: F401
        except ImportError:  # pragma: no cover
            return Health(ok=False, detail="Paket sherpa-onnx belum dipasang", extra={"loaded": False})
        return Health(
            ok=True,
            detail=f"Model siap di {self.model_dir()}" + (" (termuat)" if self._tts is not None else ""),
            extra={"loaded": self._tts is not None, "sample_rate": self._sample_rate, "speakers": self._speakers},
        )

    def voices(self) -> list[VoiceInfo]:
        count = self._speakers or 10
        return [VoiceInfo(id=str(index), name=f"Speaker {index}", lang="multi") for index in range(count)]

    async def synthesize(
        self, text: str, *, speaker: int = 0, speed: float = 1.0, lang: str = "id", seed: int | None = None
    ) -> AudioResult:
        text = (text or "").strip()
        if not text:
            raise ProviderError("Teks TTS kosong.")
        async with self.ctx.resources.acquire("local-audio"):
            tts = await self._ensure()
            import sherpa_onnx

            def run():
                config = sherpa_onnx.GenerationConfig()
                config.sid = int(speaker)
                config.speed = float(speed)
                config.num_steps = 8
                config.extra["lang"] = lang if lang in LANGUAGES else "en"
                if seed is not None:
                    config.extra["seed"] = int(seed)
                audio = tts.generate(text, config)
                return np.asarray(audio.samples, dtype=np.float32), int(audio.sample_rate)

            try:
                samples, sample_rate = await asyncio.to_thread(run)
            except Exception as exc:
                raise ProviderError(f"Supertonic gagal mensintesis: {exc}") from exc
        if len(samples) == 0:
            raise ProviderError("Supertonic mengembalikan audio kosong.")
        return AudioResult(
            samples=samples,
            sample_rate=sample_rate,
            provider=self.key,
            model="supertonic-3",
            meta={"speaker": speaker, "speed": speed, "lang": lang, "seed": seed},
        )
