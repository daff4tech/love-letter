"""Adapter STT lokal: Whisper (faster-whisper, CTranslate2 int8)."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import numpy as np

from app.services.audio.utils import decode_with_ffmpeg
from app.services.stt.base import STTProvider
from app.services.types import (
    Health,
    NotAvailable,
    ProviderError,
    STTResult,
    TranscriptSegment,
    TranscriptWord,
)

logger = logging.getLogger(__name__)

REQUIRED = ["model.bin", "config.json", "tokenizer.json", "vocabulary.json"]


class WhisperProvider(STTProvider):
    key = "whisper"
    name = "Whisper small (faster-whisper)"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._model = None
        self._lock = asyncio.Lock()

    def model_dir(self) -> Path:
        return self.ctx.settings.models_dir / "whisper-small-ct2"

    def missing_files(self) -> list[str]:
        directory = self.model_dir()
        return [name for name in REQUIRED if not (directory / name).is_file()]

    async def _ensure(self):
        if self._model is not None:
            return self._model
        async with self._lock:
            if self._model is not None:
                return self._model
            missing = self.missing_files()
            if missing:
                raise NotAvailable(
                    f"Berkas model Whisper belum lengkap di {self.model_dir()} (kurang: {', '.join(missing)}). "
                    "Jalankan scripts/setup_models.py."
                )
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:  # pragma: no cover
                raise NotAvailable("Paket faster-whisper belum dipasang.") from exc

            def build():
                return WhisperModel(
                    str(self.model_dir()),
                    device="cpu",
                    compute_type="int8",
                    cpu_threads=self.ctx.settings.llm_threads,
                )

            try:
                self._model = await asyncio.to_thread(build)
            except Exception as exc:  # pragma: no cover
                raise NotAvailable(f"Gagal memuat model Whisper: {exc}") from exc
            return self._model

    async def unload(self) -> None:
        self._model = None

    async def health(self) -> Health:
        missing = self.missing_files()
        if missing:
            return Health(ok=False, detail=f"Berkas model belum lengkap di {self.model_dir()} (kurang: {', '.join(missing)})")
        try:
            import faster_whisper  # noqa: F401
        except ImportError:  # pragma: no cover
            return Health(ok=False, detail="Paket faster-whisper belum dipasang")
        return Health(ok=True, detail=f"Model siap di {self.model_dir()}", extra={"loaded": self._model is not None})

    async def transcribe(
        self,
        audio: Path | str | np.ndarray,
        *,
        lang: str | None = None,
        word_timestamps: bool = True,
        sample_rate: int = 16000,
    ) -> STTResult:
        async with self.ctx.resources.acquire("local-audio"):
            model = await self._ensure()

            def run():
                if isinstance(audio, np.ndarray):
                    samples = np.asarray(audio, dtype=np.float32)
                    if sample_rate != 16000:
                        from app.services.audio.utils import resample

                        samples = resample(samples, sample_rate, 16000)
                else:
                    samples = decode_with_ffmpeg(audio, 16000)
                segments, info = model.transcribe(
                    samples,
                    language=lang or None,
                    word_timestamps=word_timestamps,
                    beam_size=5,
                    vad_filter=False,
                    condition_on_previous_text=False,
                )
                segments = list(segments)
                return segments, info, len(samples) / 16000.0

            try:
                segments, info, total = await asyncio.to_thread(run)
            except Exception as exc:
                raise ProviderError(f"Whisper gagal mentranskripsi: {exc}") from exc
        out_segments = [
            TranscriptSegment(text=segment.text.strip(), start=float(segment.start), end=float(segment.end))
            for segment in segments
        ]
        words: list[TranscriptWord] = []
        for segment in segments:
            for word in segment.words or []:
                words.append(TranscriptWord(word=word.word.strip(), start=float(word.start), end=float(word.end)))
        return STTResult(
            text=" ".join(segment.text for segment in out_segments).strip(),
            language=str(getattr(info, "language", lang or "")),
            duration=float(getattr(info, "duration", total) or total),
            segments=out_segments,
            words=words,
            provider=self.key,
            model="whisper-small-ct2",
        )
