#!/usr/bin/env python3
"""Mengunduh model lokal untuk D4-AI Studio.

Hanya host yang tercantum di ALLOWED_HOSTS yang boleh dihubungi. Setiap berkas
diperiksa ukuran dan checksum SHA-256-nya sebelum dipakai.

Daftar unduhan sengaja dikosongkan: lingkungan target tidak selalu bisa menjangkau
host model (Hugging Face, GitHub release asset). Lihat docs/MODEL_SOURCES.md untuk
mendapatkan model secara manual, lalu taruh di $D4AI_DATA_DIR/models.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import urllib.parse
import urllib.request
from pathlib import Path

ALLOWED_HOSTS = {"github.com", "codeload.github.com", "registry.npmjs.org", "pypi.org", "files.pythonhosted.org"}

# nama berkas relatif terhadap data dir -> (url, sha256 atau None, ukuran minimum dalam byte)
MODELS: dict[str, tuple[str, str | None, int]] = {}


def download(url: str, target: Path, sha256: str | None, min_size: int) -> None:
    host = urllib.parse.urlparse(url).hostname or ""
    if host not in ALLOWED_HOSTS:
        raise SystemExit(f"host tidak diizinkan: {host}")
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".part")
    digest = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(url, timeout=120) as response, tmp.open("wb") as handle:
        while chunk := response.read(1 << 20):
            handle.write(chunk)
            digest.update(chunk)
            size += len(chunk)
    if size < min_size:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"berkas terlalu kecil ({size} byte): {url}")
    if sha256 and digest.hexdigest() != sha256:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"checksum tidak cocok: {url}")
    tmp.replace(target)
    print(f"  ✓ {target} ({size:,} byte)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=None, help="default: $D4AI_DATA_DIR atau ~/.d4-ai-studio")
    parser.add_argument("--list", action="store_true", help="tampilkan daftar model")
    args = parser.parse_args()

    if args.list or not MODELS:
        if not MODELS:
            print("Daftar unduhan kosong. Lihat docs/MODEL_SOURCES.md untuk memperoleh model secara manual.")
        for name, (url, sha, size) in MODELS.items():
            print(f"{name}\t{url}\t{sha or '-'}\t{size}")
        return 0

    data_dir = Path(args.data_dir or os.environ.get("D4AI_DATA_DIR", "~/.d4-ai-studio")).expanduser()
    for name, (url, sha, size) in MODELS.items():
        target = data_dir / name
        if target.exists():
            print(f"  · lewati {target}")
            continue
        download(url, target, sha, size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
