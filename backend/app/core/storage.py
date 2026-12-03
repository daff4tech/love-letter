"""Penyimpanan berkas lokal untuk aset proyek."""

from __future__ import annotations

import mimetypes
import re
import shutil
from pathlib import Path

from .config import Settings, get_settings

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_name(name: str, fallback: str = "file") -> str:
    cleaned = _SAFE.sub("_", name).strip("._")
    return cleaned[:120] or fallback


class Storage:
    """Semua aset berada di bawah ``<data_dir>/projects/<project_id>/``."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def root(self) -> Path:
        self.settings.ensure_dirs()
        return self.settings.data_dir

    def project_dir(self, project_id: str) -> Path:
        path = self.settings.projects_dir / safe_name(project_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def kind_dir(self, project_id: str, kind: str) -> Path:
        path = self.project_dir(project_id) / safe_name(kind)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def allocate(self, project_id: str, kind: str, filename: str) -> Path:
        return self.kind_dir(project_id, kind) / safe_name(filename)

    def relative(self, path: Path) -> str:
        return str(Path(path).resolve().relative_to(self.root.resolve())).replace("\\", "/")

    def absolute(self, relative: str) -> Path:
        return (self.root / relative).resolve()

    def url(self, path: Path | str) -> str:
        rel = path if isinstance(path, str) else self.relative(path)
        return "/media/" + rel.lstrip("/")

    def save_bytes(self, path: Path, data: bytes) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def save_text(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def delete(self, relative: str) -> None:
        path = self.absolute(relative)
        if path.is_file():
            path.unlink()

    def delete_project(self, project_id: str) -> None:
        path = self.settings.projects_dir / safe_name(project_id)
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)

    @staticmethod
    def guess_mime(path: Path) -> str:
        mime, _ = mimetypes.guess_type(path.name)
        return mime or "application/octet-stream"


storage = Storage()
