"""Konfigurasi aplikasi.

Semua nilai dapat diubah lewat environment variable dengan prefiks ``D4AI_``
(mis. ``D4AI_DATA_DIR``, ``D4AI_MODELS_DIR``). Nilai yang bisa diubah pengguna
saat aplikasi berjalan disimpan di tabel ``settings`` (lihat
``app.services.settings_service``).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="D4AI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "D4-AI Studio"
    version: str = "0.1.0"

    # Lokasi
    data_dir: Path = REPO_ROOT / "data"
    models_dir: Path = Path.home() / ".d4-ai-studio" / "models"
    llama_dir: Path = Path.home() / ".d4-ai-studio" / "llama.cpp"
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"

    # Biner
    ffmpeg: str | None = Field(default=None, description="Path biner ffmpeg; kosong = cari otomatis")

    # Keamanan
    master_key: str | None = None
    auth_password: str | None = None
    jwt_ttl_hours: int = 24

    # Mode operasi bawaan: local | free_cloud | hybrid
    mode: str = "local"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    serve_frontend: bool = True
    cors_origins: list[str] = ["*"]

    # LLM lokal (llama.cpp server yang dikelola backend)
    llm_url: str = "http://127.0.0.1:8081"
    llm_model_file: str = "Qwen3-0.6B-Q4_K_M.gguf"
    llm_ctx: int = 2048
    llm_threads: int = 2
    llm_auto_start: bool = True

    # Worker
    worker_concurrency: int = 3
    job_max_attempts: int = 3
    reconcile_interval: float = 1.0

    # Batas ukuran unggahan (byte)
    max_upload_bytes: int = 200 * 1024 * 1024

    @property
    def db_path(self) -> Path:
        return self.data_dir / "d4ai.db"

    @property
    def projects_dir(self) -> Path:
        return self.data_dir / "projects"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.projects_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
