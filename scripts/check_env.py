#!/usr/bin/env python3
"""Memeriksa prasyarat D4-AI Studio: Python, dependensi, FFmpeg, model lokal."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["fastapi", "uvicorn", "sqlalchemy", "pydantic", "httpx", "numpy", "PIL", "imageio_ffmpeg"]
MODELS = {
    "llm (*.gguf)": "models/*.gguf",
    "tts supertonic": "models/supertonic-3",
    "stt whisper": "models/whisper-small-ct2",
}


def main() -> int:
    ok = True
    print(f"Python {sys.version.split()[0]}")
    if sys.version_info < (3, 11):
        print("  ! butuh Python 3.11+")
        ok = False

    for name in REQUIRED:
        if importlib.util.find_spec(name) is None:
            print(f"  ! paket hilang: {name}")
            ok = False
    print("  dependensi inti:", "lengkap" if ok else "belum lengkap")

    try:
        import imageio_ffmpeg

        print("  ffmpeg:", imageio_ffmpeg.get_ffmpeg_exe())
    except Exception as exc:  # noqa: BLE001
        print(f"  ! ffmpeg tidak ditemukan: {exc}")
        ok = False

    data_dir = Path(os.environ.get("D4AI_DATA_DIR", "~/.d4-ai-studio")).expanduser()
    print(f"  data dir: {data_dir}")
    for label, pattern in MODELS.items():
        target = data_dir / pattern
        found = any(target.parent.glob(target.name)) if target.parent.exists() else False
        print(f"  {'✓' if found else '·'} {label}")
        if not found:
            print("      (adapter prosedural / cloud akan dipakai)")

    frontend = ROOT / "frontend"
    if (frontend / "node_modules").exists():
        print("  frontend: node_modules terpasang")
    else:
        print("  frontend: jalankan `npm install` di frontend/")
    if (frontend / "dist").exists():
        print("  frontend: dist tersedia (backend bisa menyajikan SPA)")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
