"""Adapter TTS cloud: ElevenLabs dan Google Cloud Text-to-Speech. Status: belum teruji."""

from __future__ import annotations

import base64
import io
import logging

import httpx
import numpy as np
import soundfile as sf

from app.services.tts.base import TTSProvider
from app.services.types import AudioResult, Health, NeedsUserInput, ProviderError, VoiceInfo

logger = logging.getLogger(__name__)


def _provider_base_url(ctx, key: str, default: str) -> str:
    from app.models.orm import Provider

    session = ctx.session_factory()
    try:
        provider = session.get(Provider, key)
        if provider and provider.base_url:
            return provider.base_url.rstrip("/")
    finally:
        session.close()
    return default


class ElevenLabsProvider(TTSProvider):
    key = "elevenlabs"
    name = "ElevenLabs TTS"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=5.0))

    async def close(self) -> None:
        await self._http.aclose()

    def _api_key(self) -> str:
        key = self.ctx.secrets.get(self.key)
        if not key:
            raise NeedsUserInput("API key ElevenLabs belum diatur. Buka API Manager → ElevenLabs → Tambah key.")
        return key

    async def health(self) -> Health:
        started = self._now_ms()
        try:
            key = self._api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        url = _provider_base_url(self.ctx, self.key, "https://api.elevenlabs.io/v1")
        try:
            response = await self._http.get(f"{url}/voices", headers={"xi-api-key": key}, timeout=20.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke ElevenLabs: {exc}")
        latency = round(self._now_ms() - started, 1)
        if response.status_code == 200:
            try:
                count = len(response.json().get("voices") or [])
            except ValueError:
                count = 0
            return Health(ok=True, detail=f"Terhubung ({count} suara)", latency_ms=latency)
        if response.status_code in (401, 403):
            return Health(ok=False, detail="API key ditolak", latency_ms=latency)
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code})", latency_ms=latency)

    async def synthesize(
        self, text: str, *, speaker: int = 0, speed: float = 1.0, lang: str = "id", seed: int | None = None
    ) -> AudioResult:
        key = self._api_key()
        voice_id = self.ctx.app_settings.model_id(self.key) or "JBFqnCBsd6RMkjVDRZzb"
        url = _provider_base_url(self.ctx, self.key, "https://api.elevenlabs.io/v1")
        body = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "speed": float(speed)},
        }
        async with self.ctx.resources.acquire("api:elevenlabs"):
            try:
                response = await self._http.post(
                    f"{url}/text-to-speech/{voice_id}",
                    params={"output_format": "pcm_24000"},
                    headers={"xi-api-key": key, "Content-Type": "application/json"},
                    json=body,
                )
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi ElevenLabs: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"ElevenLabs menolak permintaan ({response.status_code}): {response.text[:300]}")
        pcm = np.frombuffer(response.content, dtype=np.int16).astype(np.float32) / 32768.0
        if len(pcm) == 0:
            raise ProviderError("ElevenLabs mengembalikan audio kosong.")
        return AudioResult(
            samples=pcm, sample_rate=24000, provider=self.key, model=voice_id,
            meta={"voice_id": voice_id, "speed": speed},
        )


class GoogleTTSProvider(TTSProvider):
    key = "google_tts"
    name = "Google Cloud Text-to-Speech"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=5.0))

    async def close(self) -> None:
        await self._http.aclose()

    def _api_key(self) -> str:
        key = self.ctx.secrets.get(self.key)
        if not key:
            raise NeedsUserInput("API key Google Cloud TTS belum diatur. Buka API Manager → Google Cloud TTS → Tambah key.")
        return key

    @staticmethod
    def _language_code(lang: str) -> str:
        return {"id": "id-ID", "en": "en-US", "ms": "ms-MY", "ja": "ja-JP", "de": "de-DE", "fr": "fr-FR"}.get(lang, lang)

    async def health(self) -> Health:
        started = self._now_ms()
        try:
            key = self._api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        url = _provider_base_url(self.ctx, self.key, "https://texttospeech.googleapis.com/v1")
        try:
            response = await self._http.get(f"{url}/voices", params={"key": key}, timeout=20.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke Google TTS: {exc}")
        latency = round(self._now_ms() - started, 1)
        if response.status_code == 200:
            try:
                count = len(response.json().get("voices") or [])
            except ValueError:
                count = 0
            return Health(ok=True, detail=f"Terhubung ({count} suara)", latency_ms=latency)
        if response.status_code in (401, 403):
            return Health(ok=False, detail="API key ditolak atau API belum diaktifkan", latency_ms=latency)
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code})", latency_ms=latency)

    def voices(self) -> list[VoiceInfo]:
        return []

    async def synthesize(
        self, text: str, *, speaker: int = 0, speed: float = 1.0, lang: str = "id", seed: int | None = None
    ) -> AudioResult:
        key = self._api_key()
        url = _provider_base_url(self.ctx, self.key, "https://texttospeech.googleapis.com/v1")
        voice_name = self.ctx.app_settings.model_id(self.key) or "id-ID-Wavenet-A"
        language_code = self._language_code(lang)
        if voice_name and not voice_name.lower().startswith(language_code.lower()):
            language_code = voice_name.rsplit("-", 1)[0] if voice_name.count("-") >= 2 else language_code
        body = {
            "input": {"text": text},
            "voice": {"languageCode": language_code, "name": voice_name},
            "audioConfig": {"audioEncoding": "LINEAR16", "speakingRate": float(speed)},
        }
        async with self.ctx.resources.acquire("api:google_tts"):
            try:
                response = await self._http.post(f"{url}/text:synthesize", params={"key": key}, json=body)
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi Google TTS: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"Google TTS menolak permintaan ({response.status_code}): {response.text[:300]}")
        try:
            audio_b64 = response.json()["audioContent"]
            data, sample_rate = sf.read(io.BytesIO(base64.b64decode(audio_b64)), dtype="float32", always_2d=True)
        except (ValueError, KeyError) as exc:
            raise ProviderError(f"Respons Google TTS tidak dikenali: {exc}") from exc
        return AudioResult(
            samples=data.mean(axis=1).astype(np.float32), sample_rate=int(sample_rate), provider=self.key,
            model=voice_name, meta={"voice": voice_name, "speed": speed, "lang": language_code},
        )
