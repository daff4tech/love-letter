"""Adapter image generation berbasis HTTP (layanan cloud).

Semua adapter di berkas ini **belum teruji** (host tidak terjangkau dari
sandbox): struktur permintaan mengikuti dokumentasi publik provider.
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from app.services.image.base import ImageProvider
from app.services.types import Health, ImageResult, NeedsUserInput, NotAvailable, ProviderError


def _http() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(connect=10.0, read=300.0, write=30.0, pool=5.0), follow_redirects=True
    )


def _size(size: tuple[int, int]) -> tuple[int, int]:
    # Kebanyakan model cloud menghasilkan kelipatan 8/16; bulatkan ke bawah.
    return max(64, int(size[0]) // 16 * 16), max(64, int(size[1]) // 16 * 16)


class PollinationsProvider(ImageProvider):
    """Pollinations Classic — tanpa API key. Kuota: 45 detik/gambar (per 3 Des 2026)."""

    key = "pollinations"
    name = "Pollinations Image"
    base_url = "https://image.pollinations.ai"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = _http()

    async def close(self) -> None:
        await self._http.aclose()

    async def health(self) -> Health:
        try:
            response = await self._http.get(f"{self.base_url}/models", timeout=15.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke Pollinations: {exc}")
        if response.status_code == 200:
            return Health(ok=True, detail="Pollinations terjangkau", extra={"models": response.json()})
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code})")

    async def generate(
        self,
        prompt: str,
        *,
        out_path: Path,
        negative_prompt: str = "",
        references: list[Path] | None = None,
        size: tuple[int, int] = (1280, 720),
        seed: int | None = None,
        title: str = "",
    ) -> ImageResult:
        width, height = _size(size)
        model = self.ctx.app_settings.model_id(self.key) or "flux"
        url = (
            f"{self.base_url}/prompt/{quote(prompt)}"
            f"?width={width}&height={height}&model={quote(model)}&nologo=true"
            + (f"&seed={int(seed)}" if seed is not None else "")
        )
        async with self.ctx.resources.acquire("api:pollinations"):
            try:
                response = await self._http.get(url)
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi Pollinations: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"Pollinations menolak permintaan ({response.status_code}): {response.text[:300]}")
        if not response.content:
            raise ProviderError("Pollinations mengembalikan gambar kosong.")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(response.content)
        return ImageResult(
            path=out_path,
            width=width,
            height=height,
            provider=self.key,
            model=model,
            meta={"ai": True, "seed": seed, "prompt": prompt, "references": len(references or [])},
        )


class HFInferenceImageProvider(ImageProvider):
    """Hugging Face Inference Providers — endpoint images OpenAI-compatible."""

    key = "hf_inference"
    name = "Hugging Face Inference (image)"
    provider_key = "huggingface"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = _http()

    async def close(self) -> None:
        await self._http.aclose()

    def _base_url(self) -> str:
        from app.services.secrets import provider_base_url

        session = self.ctx.session_factory()
        try:
            return provider_base_url(session, self.provider_key, "https://router.huggingface.co/v1").rstrip("/")
        finally:
            session.close()

    def _api_key(self) -> str:
        key = self.ctx.secrets.get(self.provider_key)
        if not key:
            raise NeedsUserInput("API key Hugging Face belum diatur. Buka API Manager → Hugging Face → Tambah key.")
        return key

    async def health(self) -> Health:
        try:
            key = self._api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        try:
            response = await self._http.get(f"{self._base_url()}/models", headers={"Authorization": f"Bearer {key}"}, timeout=15.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke Hugging Face: {exc}")
        if response.status_code == 200:
            return Health(ok=True, detail="Hugging Face terjangkau")
        if response.status_code in (401, 403):
            return Health(ok=False, detail=f"API key ditolak ({response.status_code})")
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code}): {response.text[:200]}")

    async def generate(
        self,
        prompt: str,
        *,
        out_path: Path,
        negative_prompt: str = "",
        references: list[Path] | None = None,
        size: tuple[int, int] = (1280, 720),
        seed: int | None = None,
        title: str = "",
    ) -> ImageResult:
        width, height = _size(size)
        model = self.ctx.app_settings.model_id(self.key) or "black-forest-labs/FLUX.1-schnell"
        body: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "n": 1,
            "size": f"{width}x{height}",
            "response_format": "b64_json",
        }
        if seed is not None:
            body["seed"] = int(seed)
        async with self.ctx.resources.acquire("api:huggingface"):
            try:
                response = await self._http.post(
                    f"{self._base_url()}/images/generations",
                    headers={"Authorization": f"Bearer {self._api_key()}"},
                    json=body,
                )
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi Hugging Face: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"Hugging Face menolak permintaan ({response.status_code}): {response.text[:300]}")
        try:
            item = response.json()["data"][0]
        except (ValueError, KeyError, IndexError) as exc:
            raise ProviderError(f"Respons Hugging Face tidak dikenali: {exc}") from exc
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if item.get("b64_json"):
            out_path.write_bytes(base64.b64decode(item["b64_json"]))
        elif item.get("url"):
            download = await self._http.get(item["url"])
            download.raise_for_status()
            out_path.write_bytes(download.content)
        else:
            raise ProviderError("Hugging Face tidak mengembalikan gambar.")
        return ImageResult(
            path=out_path, width=width, height=height, provider=self.key, model=model,
            meta={"ai": True, "seed": seed, "prompt": prompt},
        )


class FalImageProvider(ImageProvider):
    """fal.ai — endpoint sinkron ``fal.run``. Mendukung gambar referensi lewat data URI."""

    key = "fal_image"
    name = "fal.ai (image)"
    provider_key = "fal"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = _http()

    async def close(self) -> None:
        await self._http.aclose()

    def _base_url(self) -> str:
        from app.services.secrets import provider_base_url

        session = self.ctx.session_factory()
        try:
            return provider_base_url(session, self.provider_key, "https://fal.run").rstrip("/")
        finally:
            session.close()

    def _api_key(self) -> str:
        key = self.ctx.secrets.get(self.provider_key)
        if not key:
            raise NeedsUserInput("API key fal.ai belum diatur. Buka API Manager → fal.ai → Tambah key.")
        return key

    async def health(self) -> Health:
        try:
            key = self._api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        try:
            response = await self._http.get("https://fal.run/fal-ai/fast-sdxl", headers={"Authorization": f"Key {key}"}, timeout=15.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke fal.ai: {exc}")
        if response.status_code in (200, 405, 422):
            return Health(ok=True, detail="fal.ai terjangkau")
        if response.status_code in (401, 403):
            return Health(ok=False, detail=f"API key ditolak ({response.status_code})")
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code})")

    async def generate(
        self,
        prompt: str,
        *,
        out_path: Path,
        negative_prompt: str = "",
        references: list[Path] | None = None,
        size: tuple[int, int] = (1280, 720),
        seed: int | None = None,
        title: str = "",
    ) -> ImageResult:
        width, height = _size(size)
        model = self.ctx.app_settings.model_id(self.key) or "fal-ai/flux/schnell"
        body: dict[str, Any] = {
            "prompt": prompt,
            "image_size": {"width": width, "height": height},
            "num_images": 1,
        }
        if seed is not None:
            body["seed"] = int(seed)
        if references:
            data = Path(references[0]).read_bytes()
            mime = "image/png" if Path(references[0]).suffix.lower() == ".png" else "image/jpeg"
            body["image_url"] = f"data:{mime};base64,{base64.b64encode(data).decode()}"
        async with self.ctx.resources.acquire("api:fal"):
            try:
                response = await self._http.post(
                    f"{self._base_url()}/{model}", headers={"Authorization": f"Key {self._api_key()}"}, json=body
                )
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi fal.ai: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"fal.ai menolak permintaan ({response.status_code}): {response.text[:300]}")
        try:
            url = response.json()["images"][0]["url"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"Respons fal.ai tidak dikenali: {exc}") from exc
        download = await self._http.get(url)
        if download.status_code >= 400:
            raise ProviderError(f"Gagal mengunduh gambar fal.ai ({download.status_code})")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(download.content)
        return ImageResult(
            path=out_path, width=width, height=height, provider=self.key, model=model,
            meta={"ai": True, "seed": seed, "prompt": prompt, "references": len(references or [])},
        )


def build_pollinations(ctx) -> PollinationsProvider:
    return PollinationsProvider(ctx)


def build_hf(ctx) -> HFInferenceImageProvider:
    return HFInferenceImageProvider(ctx)


def build_fal(ctx) -> FalImageProvider:
    return FalImageProvider(ctx)


__all__ = [
    "FalImageProvider",
    "HFInferenceImageProvider",
    "PollinationsProvider",
    "build_fal",
    "build_hf",
    "build_pollinations",
    "NotAvailable",
]
