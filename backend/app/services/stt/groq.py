"""Adapter STT cloud: Groq Whisper-large-v3. Status: belum teruji."""

from __future__ import annotations

import logging
from pathlib import Path

import httpx
import numpy as np

from app.services.stt.base import STTProvider
from app.services.types import (
    Health,
    NeedsUserInput,
    ProviderError,
    STTResult,
    TranscriptSegment,
    TranscriptWord,
)

logger = logging.getLogger(__name__)


class GroqWhisperProvider(STTProvider):
    key = "groq_whisper"
    name = "Groq Whisper-large-v3"
    provider_key = "groq"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=180.0, write=60.0, pool=5.0))

    async def close(self) -> None:
        await self._http.aclose()

    def _base_url(self) -> str:
        from app.models.orm import Provider

        session = self.ctx.session_factory()
        try:
            provider = session.get(Provider, self.provider_key)
            if provider and provider.base_url:
                return provider.base_url.rstrip("/")
        finally:
            session.close()
        return "https://api.groq.com/openai/v1"

    def _api_key(self) -> str:
        key = self.ctx.secrets.get(self.provider_key)
        if not key:
            raise NeedsUserInput("API key Groq belum diatur. Buka API Manager → Groq → Tambah key.")
        return key

    async def health(self) -> Health:
        started = self._now_ms()
        try:
            key = self._api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        try:
            response = await self._http.get(
                f"{self._base_url()}/models", headers={"Authorization": f"Bearer {key}"}, timeout=20.0
            )
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke Groq: {exc}")
        latency = round(self._now_ms() - started, 1)
        if response.status_code == 200:
            return Health(ok=True, detail="Terhubung ke Groq", latency_ms=latency)
        if response.status_code in (401, 403):
            return Health(ok=False, detail="API key ditolak", latency_ms=latency)
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code})", latency_ms=latency)

    async def transcribe(
        self,
        audio: Path | str | np.ndarray,
        *,
        lang: str | None = None,
        word_timestamps: bool = True,
        sample_rate: int = 16000,
    ) -> STTResult:
        if isinstance(audio, np.ndarray):
            from app.services.audio.utils import write_audio

            import tempfile

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
                temp_path = Path(handle.name)
            write_audio(temp_path, audio, sample_rate)
            path = temp_path
        else:
            path = Path(audio)
            temp_path = None
        key = self._api_key()
        model = self.ctx.app_settings.model_id(self.key) or "whisper-large-v3"
        data = {"model": model, "response_format": "verbose_json"}
        if lang:
            data["language"] = lang
        if word_timestamps:
            data["timestamp_granularities[]"] = ["segment", "word"]
        async with self.ctx.resources.acquire("api:groq"):
            try:
                with open(path, "rb") as handle:
                    response = await self._http.post(
                        f"{self._base_url()}/audio/transcriptions",
                        headers={"Authorization": f"Bearer {key}"},
                        data=data,
                        files={"file": (path.name, handle, "audio/wav")},
                    )
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi Groq: {exc}") from exc
            finally:
                if temp_path is not None:
                    temp_path.unlink(missing_ok=True)
        if response.status_code >= 400:
            raise ProviderError(f"Groq menolak permintaan ({response.status_code}): {response.text[:300]}")
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError(f"Respons Groq tidak dikenali: {exc}") from exc
        segments = [
            TranscriptSegment(
                text=str(item.get("text", "")).strip(), start=float(item.get("start", 0.0)), end=float(item.get("end", 0.0))
            )
            for item in payload.get("segments") or []
        ]
        words = [
            TranscriptWord(
                word=str(item.get("word", "")).strip(), start=float(item.get("start", 0.0)), end=float(item.get("end", 0.0))
            )
            for item in payload.get("words") or []
        ]
        return STTResult(
            text=str(payload.get("text", "")).strip(),
            language=str(payload.get("language", lang or "")),
            duration=float(payload.get("duration", segments[-1].end if segments else 0.0)),
            segments=segments,
            words=words,
            provider=self.key,
            model=model,
        )
