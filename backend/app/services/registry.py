"""Registry adapter: resolusi entri katalog → instance provider.

Pipeline hanya bergantung pada antarmuka internal per kategori
(``LLMProvider``, ``TTSProvider``, ``ImageProvider``, dst.). Mengganti model
berarti mengganti kunci default kategori di Settings; kode pipeline tidak berubah.
"""

from __future__ import annotations

import logging
from typing import Any

from app.seed.catalog import MODELS, PROVIDERS, model_by_key
from app.services.types import Health, NotAvailable

logger = logging.getLogger(__name__)

_CATEGORY_DEFAULT_KEY = "defaults"


def _provider_row(key: str) -> dict[str, Any]:
    for provider in PROVIDERS:
        if provider["key"] == key:
            return provider
    return {}


def _build(adapter: str, ctx: Any, entry: dict[str, Any]) -> Any:
    """Buat instance adapter. Impor dilakukan lazily agar startup tetap ringan."""
    if adapter == "llama_cpp":
        from app.services.llm.llama_cpp import LlamaCppProvider

        return LlamaCppProvider(ctx)
    if adapter == "gemini":
        from app.services.llm.gemini import GeminiProvider

        return GeminiProvider(ctx)
    if adapter == "openai_compat":
        from app.services.llm.openai_compat import OpenAICompatProvider

        provider = _provider_row(entry.get("provider_key", ""))
        return OpenAICompatProvider(
            ctx,
            key=entry["key"],
            name=entry["name"],
            provider_key=entry.get("provider_key", entry["key"]),
            default_base_url=provider.get("base_url", ""),
            requires_key=bool(provider.get("requires_key", True)),
        )
    if adapter == "supertonic":
        from app.services.tts.supertonic import SupertonicProvider

        return SupertonicProvider(ctx)
    if adapter == "piper":
        from app.services.tts.piper import PiperProvider

        return PiperProvider(ctx)
    if adapter == "kokoro":
        from app.services.tts.kokoro import KokoroProvider

        return KokoroProvider(ctx)
    if adapter == "elevenlabs":
        from app.services.tts.cloud import ElevenLabsProvider

        return ElevenLabsProvider(ctx)
    if adapter == "google_tts":
        from app.services.tts.cloud import GoogleTTSProvider

        return GoogleTTSProvider(ctx)
    if adapter == "whisper":
        from app.services.stt.whisper import WhisperProvider

        return WhisperProvider(ctx)
    if adapter == "groq_whisper":
        from app.services.stt.groq import GroqWhisperProvider

        return GroqWhisperProvider(ctx)
    if adapter == "procedural_image":
        from app.services.image.procedural import ProceduralImageProvider

        return ProceduralImageProvider(ctx)
    if adapter == "comfyui_image":
        from app.services.comfyui import ComfyUIImageProvider

        return ComfyUIImageProvider(ctx)
    if adapter == "pollinations":
        from app.services.image.cloud import PollinationsProvider

        return PollinationsProvider(ctx)
    if adapter == "hf_inference":
        from app.services.image.cloud import HFInferenceImageProvider

        return HFInferenceImageProvider(ctx)
    if adapter == "fal_image":
        from app.services.image.cloud import FalImageProvider

        return FalImageProvider(ctx)
    if adapter == "kenburns":
        from app.services.video.kenburns import KenBurnsProvider

        return KenBurnsProvider(ctx)
    if adapter == "comfyui_video":
        from app.services.comfyui import ComfyUIVideoProvider

        provider = ComfyUIVideoProvider(ctx)
        provider.key = entry["key"]
        provider.name = entry["name"]
        return provider
    if adapter == "fal_video":
        from app.services.video.cloud import FalVideoProvider

        return FalVideoProvider(ctx)
    if adapter == "procedural_music":
        from app.services.audio.providers import ProceduralMusic

        return ProceduralMusic(ctx)
    if adapter == "comfyui_music":
        from app.services.comfyui import ComfyUIMusicProvider

        return ComfyUIMusicProvider(ctx)
    if adapter == "procedural_sfx":
        from app.services.audio.providers import ProceduralSFX

        return ProceduralSFX(ctx)
    if adapter == "comfyui_sfx":
        from app.services.comfyui import ComfyUISFXProvider

        return ComfyUISFXProvider(ctx)
    if adapter == "lanczos":
        from app.services.upscale import LanczosUpscale

        return LanczosUpscale(ctx)
    if adapter == "comfyui_upscale":
        from app.services.comfyui import ComfyUIUpscaleProvider

        return ComfyUIUpscaleProvider(ctx)
    raise NotAvailable(f"Adapter '{adapter}' belum diimplementasikan.")


IMPLEMENTED = {
    "llama_cpp", "gemini", "openai_compat", "supertonic", "piper", "kokoro", "elevenlabs", "google_tts",
    "whisper", "groq_whisper", "procedural_image", "comfyui_image", "pollinations", "hf_inference",
    "fal_image", "kenburns", "comfyui_video", "fal_video", "procedural_music", "comfyui_music",
    "procedural_sfx", "comfyui_sfx", "lanczos", "comfyui_upscale",
}


class AdapterRegistry:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self._instances: dict[str, Any] = {}

    # --- resolusi ---------------------------------------------------------

    def entry(self, key: str) -> dict[str, Any]:
        entry = model_by_key(key)
        if entry is None:
            raise NotAvailable(f"Model '{key}' tidak ada di katalog.")
        return entry

    def implemented(self, entry: dict[str, Any]) -> bool:
        return entry.get("adapter", "") in IMPLEMENTED

    def default_key(self, category: str) -> str:
        return self.ctx.app_settings.model_default(category) or ""

    def get(self, key: str) -> Any:
        """Instance adapter untuk kunci model (dibuat sekali, dipakai ulang)."""
        entry = self.entry(key)
        if key not in self._instances:
            self._instances[key] = _build(entry.get("adapter", ""), self.ctx, entry)
        return self._instances[key]

    def for_category(self, category: str, key: str | None = None) -> tuple[str, Any]:
        """Kembalikan (kunci_model, adapter) untuk sebuah kategori."""
        chosen = key or self.default_key(category)
        if not chosen:
            raise NotAvailable(f"Belum ada model default untuk kategori '{category}'. Atur di Model Library.")
        return chosen, self.get(chosen)

    async def resolve(self, category: str, key: str | None = None) -> tuple[str, Any]:
        """ seperti ``for_category``, tetapi pada mode hybrid jatuh ke adapter cloud bila adapter lokal tidak sehat."""
        if key:
            return key, self.get(key)
        chosen = self.default_key(category)
        if not chosen:
            raise NotAvailable(f"Belum ada model default untuk kategori '{category}'. Atur di Model Library.")
        if self.ctx.app_settings.get("mode", "local") == "hybrid":
            local = self.ctx.app_settings.model_default(category, "local")
            cloud = self.ctx.app_settings.model_default(category, "free_cloud")
            if chosen == local and cloud and cloud != local:
                health = await self.health(chosen)
                if not health.ok:
                    logger.info(
                        "Mode hybrid: adapter lokal '%s' tidak tersedia (%s); memakai '%s'.",
                        chosen, health.detail, cloud,
                    )
                    chosen = cloud
        return chosen, self.get(chosen)

    # --- katalog ----------------------------------------------------------

    def describe(self, entry: dict[str, Any]) -> dict[str, Any]:
        """Entri katalog diperkaya status ketersediaan (tanpa memanggil API)."""
        implemented = self.implemented(entry)
        provider_key = entry.get("provider_key", "")
        configured = bool(self.ctx.secrets.has(provider_key)) if entry.get("requires_key") else True
        if not implemented:
            status = "Belum tersedia"
        elif entry.get("requires_key") and not configured:
            status = "Butuh API key"
        elif entry.get("requires_gpu"):
            status = "Butuh GPU"
        else:
            status = "Tersedia"
        data = dict(entry)
        data.update(
            {
                "implemented": implemented,
                "configured": configured,
                "status": status,
                "is_default": self.default_key(entry["category"]) == entry["key"],
                "checked_at": "3 Des 2026",
            }
        )
        return data

    def catalog(self, category: str | None = None) -> list[dict[str, Any]]:
        return [self.describe(entry) for entry in MODELS if category is None or entry["category"] == category]

    async def health(self, key: str) -> Health:
        entry = self.entry(key)
        if not self.implemented(entry):
            return Health(ok=False, detail="Adapter belum diimplementasikan.", extra={"implemented": False})
        try:
            return await self.get(key).health()
        except NotAvailable as exc:
            return Health(ok=False, detail=str(exc))
        except Exception as exc:  # pragma: no cover - adapter tidak boleh mematikan endpoint
            logger.exception("Pemeriksaan kesehatan adapter %s gagal", key)
            return Health(ok=False, detail=f"Kesalahan: {exc}")

    async def close_all(self) -> None:
        for instance in self._instances.values():
            close = getattr(instance, "close", None)
            if close is None:
                continue
            try:
                await close()
            except Exception:  # pragma: no cover
                logger.warning("Gagal menutup adapter", exc_info=True)
        self._instances.clear()
