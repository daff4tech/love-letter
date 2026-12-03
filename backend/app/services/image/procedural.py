"""Adapter gambar prosedural — kartu storyboard bergaya. **Bukan AI.**

Dipakai sebagai pengganti yang jujur ketika tidak ada model image generation
yang tersedia: gambar dibuat dari hash prompt (palet, bentuk, komposisi),
bukan dari model generatif. Semua aset yang dihasilkan adapter ini diberi
label ``ai: False`` pada metadata.
"""

from __future__ import annotations

import asyncio
import colorsys
import hashlib
import math
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.services.image.base import ImageProvider
from app.services.types import Health, ImageResult, ProviderError

LABEL = "KARTU PROSEDURAL — BUKAN AI"

_FONT_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]
_FONT_REGULAR = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
]


def _font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in candidates:
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:  # pragma: no cover
                continue
    return ImageFont.load_default(size=size)


def _rgb(hue: float, saturation: float, value: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(hue % 1.0, saturation, value)
    return int(r * 255), int(g * 255), int(b * 255)


def _background(width: int, height: int, digest: bytes) -> Image.Image:
    hue = digest[0] / 255.0
    top = np.array(_rgb(hue, 0.62, 0.20), dtype=np.float32)
    bottom = np.array(_rgb(hue + 0.09 + digest[1] / 255.0 * 0.2, 0.55, 0.42), dtype=np.float32)
    ramp = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    canvas = top[None, None, :] * (1.0 - ramp) + bottom[None, None, :] * ramp
    canvas = np.repeat(canvas, width, axis=1)

    # Cahaya radial lembut di sekitar titik fokus.
    fx = 0.3 + 0.4 * (digest[2] / 255.0)
    fy = 0.28 + 0.25 * (digest[3] / 255.0)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    distance = np.sqrt(((xx / width) - fx) ** 2 + ((yy / height) - fy) ** 2)
    glow = np.clip(1.0 - distance / 0.55, 0.0, 1.0) ** 2
    accent = np.array(_rgb(hue + 0.52, 0.45, 0.95), dtype=np.float32)
    canvas = canvas + glow[..., None] * (accent - canvas) * 0.38

    # Vignette.
    vignette = 1.0 - 0.45 * np.clip(distance / 0.9, 0.0, 1.0) ** 1.6
    canvas = canvas * vignette[..., None]
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="RGB")


def _hills(image: Image.Image, digest: bytes) -> None:
    width, height = image.size
    draw = ImageDraw.Draw(image, "RGBA")
    hue = digest[0] / 255.0
    for layer in range(3):
        base = height * (0.62 + 0.11 * layer)
        amplitude = height * (0.05 + 0.02 * layer)
        phase = digest[4 + layer] / 255.0 * math.tau
        points = [(0, height)]
        for x in range(0, width + 16, 16):
            y = base + amplitude * math.sin(phase + x / width * (2.0 + layer))
            points.append((x, y))
        points.append((width, height))
        shade = 0.30 - 0.07 * layer
        draw.polygon(points, fill=(*_rgb(hue + 0.04 * layer, 0.5, max(0.06, shade)), 235))


def _particles(image: Image.Image, digest: bytes) -> None:
    width, height = image.size
    draw = ImageDraw.Draw(image, "RGBA")
    rng = np.random.default_rng(int.from_bytes(digest[8:16], "big"))
    for _ in range(46):
        x = float(rng.uniform(0, width))
        y = float(rng.uniform(0, height * 0.6))
        radius = float(rng.uniform(1.0, 3.2))
        alpha = int(rng.uniform(60, 170))
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(255, 255, 255, alpha))
    image.paste(image.filter(ImageFilter.GaussianBlur(0.6)), (0, 0))


def _text_block(
    image: Image.Image,
    *,
    title: str,
    prompt: str,
    references: list[Path],
) -> None:
    width, height = image.size
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    pad = int(height * 0.045)

    # Label kejujuran di kiri atas.
    label_font = _font(_FONT_BOLD, max(12, int(height * 0.026)))
    box = draw.textbbox((0, 0), LABEL, font=label_font)
    lw, lh = box[2] - box[0], box[3] - box[1]
    draw.rounded_rectangle((pad, pad, pad + lw + 24, pad + lh + 16), radius=8, fill=(0, 0, 0, 170))
    draw.text((pad + 12, pad + 6), LABEL, font=label_font, fill=(255, 214, 102, 255))

    # Thumbnail referensi karakter di kanan atas.
    thumb = int(height * 0.17)
    x = width - pad - thumb
    for reference in references[:3]:
        try:
            with Image.open(reference) as ref:
                ref = ref.convert("RGB").resize((thumb, thumb), Image.LANCZOS)
            overlay.paste(ref, (x, pad))
            draw.rectangle((x, pad, x + thumb - 1, pad + thumb - 1), outline=(255, 255, 255, 190), width=2)
        except (OSError, ValueError):
            pass
        x -= thumb + 10

    # Panel teks di bagian bawah.
    panel_top = int(height * 0.60)
    draw.rectangle((0, panel_top, width, height), fill=(0, 0, 0, 120))
    title_font = _font(_FONT_BOLD, max(20, int(height * 0.062)))
    body_font = _font(_FONT_REGULAR, max(14, int(height * 0.034)))
    y = panel_top + pad // 2
    if title:
        draw.text((pad, y), title[:60], font=title_font, fill=(255, 255, 255, 255))
        y += int(height * 0.085)
    lines = textwrap.wrap(" ".join(prompt.split()), width=max(30, int(width / (height * 0.0185))))[:6]
    for line in lines:
        draw.text((pad, y), line, font=body_font, fill=(232, 236, 244, 235))
        y += int(height * 0.046)

    brand_font = _font(_FONT_REGULAR, max(11, int(height * 0.024)))
    brand = "D4-AI Studio"
    box = draw.textbbox((0, 0), brand, font=brand_font)
    draw.text((width - pad - (box[2] - box[0]), height - pad // 2 - (box[3] - box[1])), brand,
              font=brand_font, fill=(255, 255, 255, 150))
    image.paste(Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB"))


def render_card(
    *,
    prompt: str,
    out_path: Path,
    size: tuple[int, int] = (1280, 720),
    seed: int | None = None,
    title: str = "",
    references: list[Path] | None = None,
) -> Path:
    width, height = max(64, int(size[0])), max(64, int(size[1]))
    key = f"{seed if seed is not None else ''}|{title}|{prompt}"
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    image = _background(width, height, digest)
    _hills(image, digest)
    _particles(image, digest)
    _text_block(image, title=title, prompt=prompt, references=list(references or []))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(out_path, format="PNG")
    return out_path


class ProceduralImageProvider(ImageProvider):
    key = "procedural"
    name = "Kartu Prosedural (bukan AI)"

    async def health(self) -> Health:
        try:
            import PIL  # noqa: F401
        except ImportError:  # pragma: no cover
            return Health(ok=False, detail="Pillow belum dipasang")
        return Health(ok=True, detail="Selalu tersedia (render lokal, bukan AI)", extra={"ai": False})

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
        if not (prompt or title).strip():
            raise ProviderError("Prompt gambar kosong.")
        async with self.ctx.resources.acquire("local-cpu"):
            path = await asyncio.to_thread(
                render_card,
                prompt=prompt,
                out_path=Path(out_path),
                size=size,
                seed=seed,
                title=title,
                references=list(references or []),
            )
        return ImageResult(
            path=path,
            width=int(size[0]),
            height=int(size[1]),
            provider=self.key,
            model="procedural-card-v1",
            meta={"ai": False, "seed": seed, "prompt": prompt, "negative_prompt": negative_prompt},
        )
