"""Klien ComfyUI (HTTP) dan adapter berbasis template workflow. **Belum teruji.**

Protokol yang dipakai mengikuti API publik ComfyUI: ``GET /system_stats``,
``POST /upload/image``, ``POST /prompt``, ``GET /history/{id}``, ``GET /view``.
Karena node untuk model video/musik/SFX/upscale bergantung pada custom node
yang terpasang, adapter kategori itu requiring template workflow dari pengguna
(format API ComfyUI dengan placeholder ``{{prompt}}``, ``{{image}}``, dst.).
"""

from __future__ import annotations

import asyncio
import json
import random
import shutil
import uuid
from pathlib import Path
from typing import Any

import httpx

from app.schemas.stage_data import CameraMove
from app.services.audio.providers import MusicProvider, SFXProvider
from app.services.image.base import ImageProvider
from app.services.types import (
    AudioResult,
    Health,
    ImageResult,
    NotAvailable,
    ProviderError,
    VideoResult,
)
from app.services.upscale import UpscaleProvider
from app.services.video.base import VideoProvider

DEFAULT_URL = "http://127.0.0.1:8188"

# Template bawaan hanya memakai node inti ComfyUI.
TXT2IMG: dict[str, Any] = {
    "3": {
        "class_type": "KSampler",
        "inputs": {
            "seed": "{{seed}}", "steps": 24, "cfg": 7.0, "sampler_name": "euler", "scheduler": "normal",
            "denoise": 1.0, "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
            "latent_image": ["5", 0],
        },
    },
    "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "{{checkpoint}}"}},
    "5": {"class_type": "EmptyLatentImage", "inputs": {"width": "{{width}}", "height": "{{height}}", "batch_size": 1}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{prompt}}", "clip": ["4", 1]}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{negative_prompt}}", "clip": ["4", 1]}},
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
    "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "d4ai", "images": ["8", 0]}},
}

IMG2IMG: dict[str, Any] = {
    "1": {"class_type": "LoadImage", "inputs": {"image": "{{image}}"}},
    "2": {"class_type": "VAEEncode", "inputs": {"pixels": ["1", 0], "vae": ["4", 2]}},
    "3": {
        "class_type": "KSampler",
        "inputs": {
            "seed": "{{seed}}", "steps": 24, "cfg": 7.0, "sampler_name": "euler", "scheduler": "normal",
            "denoise": 0.62, "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
            "latent_image": ["2", 0],
        },
    },
    "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "{{checkpoint}}"}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{prompt}}", "clip": ["4", 1]}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{negative_prompt}}", "clip": ["4", 1]}},
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
    "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "d4ai", "images": ["8", 0]}},
}


def render_template(template: Any, values: dict[str, Any]) -> Any:
    """Ganti placeholder ``{{nama}}`` di dalam workflow (rekursif)."""

    def convert(value: Any) -> Any:
        if isinstance(value, str):
            for key, replacement in values.items():
                token = "{{" + key + "}}"
                if value == token:
                    return replacement
                if token in value:
                    value = value.replace(token, str(replacement))
            return value
        if isinstance(value, dict):
            return {key: convert(item) for key, item in value.items()}
        if isinstance(value, list):
            return [convert(item) for item in value]
        return value

    return convert(template)


class ComfyUIClient:
    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self._http = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=5.0, read=120.0, write=60.0, pool=5.0), follow_redirects=True
        )

    async def close(self) -> None:
        await self._http.aclose()

    def base_url(self) -> str:
        return str(self.ctx.app_settings.get("comfyui_url", DEFAULT_URL) or DEFAULT_URL).rstrip("/")

    async def health(self) -> Health:
        url = self.base_url()
        try:
            response = await self._http.get(f"{url}/system_stats", timeout=8.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"ComfyUI tidak terjangkau di {url}: {exc}")
        if response.status_code != 200:
            return Health(ok=False, detail=f"ComfyUI mengembalikan {response.status_code} di {url}")
        try:
            stats = response.json()
        except ValueError:  # pragma: no cover
            stats = {}
        version = (stats.get("system") or {}).get("comfyui_version", "?")
        return Health(ok=True, detail=f"ComfyUI {version} berjalan di {url}", extra={"version": version})

    def custom_template(self, name: str) -> dict[str, Any] | None:
        raw = (self.ctx.app_settings.get("comfyui_workflows", {}) or {}).get(name)
        if not raw:
            return None
        if isinstance(raw, dict):
            return raw
        try:
            parsed = json.loads(raw)
        except ValueError as exc:
            raise ProviderError(f"Template workflow ComfyUI '{name}' bukan JSON yang valid: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ProviderError(f"Template workflow ComfyUI '{name}' harus berupa objek JSON.")
        return parsed

    async def checkpoint(self) -> str:
        configured = str(self.ctx.app_settings.get("comfyui_checkpoint", "") or "")
        if configured:
            return configured
        try:
            response = await self._http.get(f"{self.base_url()}/object_info/CheckpointLoaderSimple", timeout=20.0)
            info = response.json()
            options = info["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"][0]
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise NotAvailable(f"Tidak dapat membaca daftar checkpoint dari ComfyUI: {exc}") from exc
        if not options:
            raise NotAvailable("Tidak ada checkpoint terpasang di ComfyUI. Pasang model lalu isi 'comfyui_checkpoint' di Settings.")
        return str(options[0])

    async def upload_image(self, path: Path) -> str:
        path = Path(path)
        try:
            response = await self._http.post(
                f"{self.base_url()}/upload/image",
                files={"image": (path.name, path.read_bytes(), "application/octet-stream")},
                data={"overwrite": "true", "type": "input"},
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"Gagal mengunggah gambar ke ComfyUI: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"ComfyUI menolak unggahan ({response.status_code}): {response.text[:300]}")
        try:
            return str(response.json()["name"])
        except (ValueError, KeyError) as exc:
            raise ProviderError(f"Respons unggah ComfyUI tidak dikenali: {exc}") from exc

    async def run(self, workflow: dict[str, Any], out_dir: Path, *, extensions: tuple[str, ...]) -> list[Path]:
        url = self.base_url()
        try:
            response = await self._http.post(
                f"{url}/prompt", json={"prompt": workflow, "client_id": uuid.uuid4().hex}
            )
        except httpx.HTTPError as exc:
            raise NotAvailable(f"ComfyUI tidak terjangkau di {url}: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"ComfyUI menolak workflow ({response.status_code}): {response.text[:600]}")
        try:
            prompt_id = str(response.json()["prompt_id"])
        except (ValueError, KeyError) as exc:
            raise ProviderError(f"Respons ComfyUI tidak memuat prompt_id: {exc}") from exc

        deadline = asyncio.get_running_loop().time() + 1800.0
        entry: dict[str, Any] | None = None
        while asyncio.get_running_loop().time() < deadline:
            await asyncio.sleep(1.0)
            try:
                history = await self._http.get(f"{url}/history/{prompt_id}", timeout=30.0)
                data = history.json()
            except (httpx.HTTPError, ValueError):
                continue
            entry = data.get(prompt_id)
            if entry and entry.get("outputs"):
                break
            status = (entry or {}).get("status") or {}
            if status.get("status_str") == "error":
                raise ProviderError(f"ComfyUI gagal menjalankan workflow: {json.dumps(status.get('messages', []))[:600]}")
        if not entry or not entry.get("outputs"):
            raise ProviderError("ComfyUI tidak menghasilkan keluaran dalam batas waktu.")

        out_dir.mkdir(parents=True, exist_ok=True)
        files: list[Path] = []
        for node in entry["outputs"].values():
            for key in ("images", "videos", "gifs", "audio"):
                for item in node.get(key, []) or []:
                    filename = str(item.get("filename", ""))
                    if not filename.lower().endswith(extensions):
                        continue
                    params = {
                        "filename": filename,
                        "subfolder": item.get("subfolder", ""),
                        "type": item.get("type", "output"),
                    }
                    download = await self._http.get(f"{url}/view", params=params, timeout=300.0)
                    if download.status_code >= 400:
                        raise ProviderError(f"Gagal mengunduh keluaran ComfyUI ({download.status_code})")
                    target = out_dir / f"{uuid.uuid4().hex[:8]}_{Path(filename).name}"
                    target.write_bytes(download.content)
                    files.append(target)
        if not files:
            raise ProviderError(f"ComfyUI tidak menghasilkan berkas dengan ekstensi {extensions}.")
        return files


def _random_seed(seed: int | None) -> int:
    return int(seed) if seed is not None else random.randint(0, 2**31 - 1)


class _ComfyUIBase:
    template_name: str = ""
    extensions: tuple[str, ...] = (".png",)
    resource: str = "local-gpu"

    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self.client = ComfyUIClient(ctx)

    async def close(self) -> None:
        await self.client.close()

    async def health(self) -> Health:
        return await self.client.health()

    def _template(self, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
        template = self.client.custom_template(self.template_name)
        if template is not None:
            return template
        if fallback is not None:
            return fallback
        raise NotAvailable(
            f"Workflow ComfyUI untuk '{self.template_name}' belum diberikan. "
            "Tempelkan workflow JSON (format API) di Settings → ComfyUI Workflows."
        )

    async def _run(self, template: dict[str, Any], values: dict[str, Any], out_path: Path) -> list[Path]:
        if "{{checkpoint}}" in json.dumps(template):
            values["checkpoint"] = await self.client.checkpoint()
        workflow = render_template(template, values)
        scratch = out_path.parent / "_comfy" / uuid.uuid4().hex[:8]
        async with self.ctx.resources.acquire(self.resource):
            files = await self.client.run(workflow, scratch, extensions=self.extensions)
        return files


class ComfyUIImageProvider(_ComfyUIBase, ImageProvider):
    key = "comfyui"
    name = "ComfyUI (lokal)"
    template_name = "image"
    extensions = (".png", ".jpg", ".jpeg", ".webp")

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
        from PIL import Image

        out_path = Path(out_path)
        references = list(references or [])
        template = self._template(IMG2IMG if references else TXT2IMG)
        values: dict[str, Any] = {
            "prompt": prompt,
            "negative_prompt": negative_prompt or "blurry, low quality, distorted, watermark, text",
            "seed": _random_seed(seed),
            "width": int(size[0]) // 8 * 8,
            "height": int(size[1]) // 8 * 8,
        }
        if references:
            values["image"] = await self.client.upload_image(references[0])
        files = await self._run(template, values, out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(files[0]), str(out_path))
        shutil.rmtree(files[0].parent, ignore_errors=True)
        with Image.open(out_path) as image:
            width, height = image.size
        return ImageResult(
            path=out_path, width=width, height=height, provider=self.key, model="comfyui",
            meta={"ai": True, "seed": values["seed"], "prompt": prompt, "references": len(references)},
        )


class ComfyUIVideoProvider(_ComfyUIBase, VideoProvider):
    key = "comfyui_video"
    name = "ComfyUI (video)"
    template_name = "video"
    extensions = (".mp4", ".webm", ".mov", ".mkv")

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
        from app.services.render.ffmpeg import probe

        out_path = Path(out_path)
        template = self._template()
        values = {
            "prompt": prompt,
            "image": await self.client.upload_image(Path(image)),
            "frames": max(1, int(round(duration * fps))),
            "fps": int(fps),
            "width": int(size[0]) // 8 * 8,
            "height": int(size[1]) // 8 * 8,
            "seed": _random_seed(seed),
        }
        files = await self._run(template, values, out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(files[0]), str(out_path))
        shutil.rmtree(files[0].parent, ignore_errors=True)
        info = await asyncio.to_thread(probe, out_path)
        return VideoResult(
            path=out_path, duration=info.duration, fps=int(fps), width=info.width, height=info.height,
            provider=self.key, model="comfyui", meta={"ai": True, "prompt": prompt, "seed": values["seed"]},
        )


class _ComfyUIAudioBase(_ComfyUIBase):
    extensions = (".wav", ".flac", ".mp3", ".ogg")
    resource = "local-gpu"

    async def _audio(self, prompt: str, duration: float, out: Path, seed: int | None) -> AudioResult:
        from app.services.audio.utils import SAMPLE_RATE, decode_with_ffmpeg, write_audio

        out = Path(out)
        template = self._template()
        values = {"prompt": prompt, "duration": round(float(duration), 2), "seconds": round(float(duration), 2),
                  "seed": _random_seed(seed)}
        files = await self._run(template, values, out)
        samples = await asyncio.to_thread(decode_with_ffmpeg, files[0], SAMPLE_RATE)
        shutil.rmtree(files[0].parent, ignore_errors=True)
        write_audio(out, samples, SAMPLE_RATE)
        return AudioResult(
            samples=samples, sample_rate=SAMPLE_RATE, provider=self.key, model="comfyui",
            meta={"ai": True, "prompt": prompt},
        )


class ComfyUIMusicProvider(_ComfyUIAudioBase, MusicProvider):
    key = "comfyui_music"
    name = "ComfyUI (musik)"
    template_name = "music"

    async def generate(self, mood: str, duration: float, out: Path, *, seed: int | None = None) -> AudioResult:
        return await self._audio(f"{mood} instrumental background music, cinematic", duration, out, seed)


class ComfyUISFXProvider(_ComfyUIAudioBase, SFXProvider):
    key = "comfyui_sfx"
    name = "ComfyUI (SFX)"
    template_name = "sfx"

    async def generate(self, cues: list[str], duration: float, out: Path, *, seed: int | None = None) -> AudioResult:
        return await self._audio(", ".join(cues), duration, out, seed)


class ComfyUIUpscaleProvider(_ComfyUIBase, UpscaleProvider):
    key = "comfyui_upscale"
    name = "ComfyUI (upscale)"
    template_name = "upscale"
    extensions = (".png", ".jpg", ".jpeg", ".webp")

    async def upscale(self, src: Path, out: Path, *, scale: int = 2) -> ImageResult:
        from PIL import Image

        out = Path(out)
        template = self._template()
        values = {"image": await self.client.upload_image(Path(src)), "scale": max(1, min(4, int(scale)))}
        files = await self._run(template, values, out)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(files[0]), str(out))
        shutil.rmtree(files[0].parent, ignore_errors=True)
        with Image.open(out) as image:
            width, height = image.size
        return ImageResult(path=out, width=width, height=height, provider=self.key, model="comfyui",
                           meta={"ai": True, "scale": scale})
