"""Adapter video generation berbasis HTTP — fal.ai. **Belum teruji.**"""

from __future__ import annotations

import base64
from pathlib import Path

import httpx

from app.schemas.stage_data import CameraMove
from app.services.types import Health, NeedsUserInput, ProviderError, VideoResult
from app.services.video.base import VideoProvider


class FalVideoProvider(VideoProvider):
    key = "fal_video"
    name = "fal.ai (video)"
    provider_key = "fal"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=900.0, write=60.0, pool=5.0), follow_redirects=True
        )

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
            response = await self._http.get(
                "https://fal.run/fal-ai/fast-sdxl", headers={"Authorization": f"Key {key}"}, timeout=15.0
            )
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke fal.ai: {exc}")
        if response.status_code in (200, 405, 422):
            return Health(ok=True, detail="fal.ai terjangkau")
        if response.status_code in (401, 403):
            return Health(ok=False, detail=f"API key ditolak ({response.status_code})")
        return Health(ok=False, detail=f"Respons tidak terduga ({response.status_code})")

    async def animate(
        self,
        image: Path,
        *,
        out_path: Path,
        prompt: str = "",
        duration: float = 5.0,
        fps: int = 24,
        size: tuple[int, int] = (1280, 720),
        camera: CameraMove | None = None,
        seed: int | None = None,
    ) -> VideoResult:
        image = Path(image)
        if not image.is_file():
            raise ProviderError(f"Gambar sumber tidak ditemukan: {image}")
        model = self.ctx.app_settings.model_id(self.key) or "fal-ai/wan-i2v"
        mime = "image/png" if image.suffix.lower() == ".png" else "image/jpeg"
        body = {
            "prompt": prompt,
            "image_url": f"data:{mime};base64,{base64.b64encode(image.read_bytes()).decode()}",
        }
        if seed is not None:
            body["seed"] = int(seed)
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
            url = response.json()["video"]["url"]
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderError(f"Respons fal.ai tidak dikenali: {exc}") from exc
        download = await self._http.get(url)
        if download.status_code >= 400:
            raise ProviderError(f"Gagal mengunduh video fal.ai ({download.status_code})")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(download.content)
        return VideoResult(
            path=Path(out_path),
            duration=float(duration),
            fps=int(fps),
            width=int(size[0]),
            height=int(size[1]),
            provider=self.key,
            model=model,
            meta={"ai": True, "prompt": prompt, "seed": seed},
        )
