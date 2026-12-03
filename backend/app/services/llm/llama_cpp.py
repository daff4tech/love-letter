"""Adapter LLM lokal: llama.cpp server (HTTP OpenAI-compatible)."""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.services.llm.base import LLMProvider, Message
from app.services.types import Health, LLMResult, NotAvailable, ProviderError

logger = logging.getLogger(__name__)


class LlamaCppProvider(LLMProvider):
    key = "llama_cpp"
    name = "llama.cpp (lokal)"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._proc: subprocess.Popen | None = None
        self._start_lock = asyncio.Lock()
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=5.0, read=600.0, write=30.0, pool=5.0))
        self._log_file = None

    # --- lokasi berkas ----------------------------------------------------

    @property
    def base_url(self) -> str:
        return self.ctx.settings.llm_url.rstrip("/")

    def find_binary(self) -> Path | None:
        llama_dir = self.ctx.settings.llama_dir
        if llama_dir.exists():
            for candidate in sorted(llama_dir.glob("**/llama-server")):
                if candidate.is_file():
                    return candidate
        which = shutil.which("llama-server")
        return Path(which) if which else None

    def find_model(self) -> Path | None:
        models_dir = self.ctx.settings.models_dir
        configured = models_dir / self.ctx.settings.llm_model_file
        if configured.is_file():
            return configured
        if models_dir.exists():
            ggufs = sorted(models_dir.glob("*.gguf"))
            if ggufs:
                return ggufs[0]
        return None

    def list_local_models(self) -> list[str]:
        models_dir = self.ctx.settings.models_dir
        if not models_dir.exists():
            return []
        return sorted(p.name for p in models_dir.glob("*.gguf"))

    # --- siklus hidup server ---------------------------------------------

    async def _is_up(self) -> bool:
        try:
            response = await self._http.get(f"{self.base_url}/health", timeout=3.0)
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def ensure_server(self, timeout: float = 180.0) -> None:
        if await self._is_up():
            return
        async with self._start_lock:
            if await self._is_up():
                return
            if not self.ctx.settings.llm_auto_start:
                raise NotAvailable(
                    f"Server LLM lokal tidak berjalan di {self.base_url} dan auto-start dimatikan."
                )
            binary = self.find_binary()
            if binary is None:
                raise NotAvailable(
                    f"Biner llama-server tidak ditemukan di {self.ctx.settings.llama_dir}. "
                    "Jalankan scripts/setup_models.py atau atur D4AI_LLAMA_DIR."
                )
            model = self.find_model()
            if model is None:
                raise NotAvailable(
                    f"Model GGUF tidak ditemukan di {self.ctx.settings.models_dir}. "
                    "Jalankan scripts/setup_models.py atau atur D4AI_LLM_MODEL_FILE."
                )
            parsed = urlparse(self.base_url)
            host = parsed.hostname or "127.0.0.1"
            port = parsed.port or 8081
            log_dir = self.ctx.settings.data_dir / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            self._log_file = open(log_dir / "llama-server.log", "ab")
            env = os.environ.copy()
            lib_dir = str(binary.parent)
            env["LD_LIBRARY_PATH"] = lib_dir + (os.pathsep + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
            command = [
                str(binary),
                "-m", str(model),
                "--host", host,
                "--port", str(port),
                "-c", str(self.ctx.settings.llm_ctx),
                "-t", str(self.ctx.settings.llm_threads),
                "-ctk", "q8_0",
                "-ctv", "q8_0",
                "--alias", "local",
            ]
            logger.info("Menjalankan llama-server: %s", " ".join(command))
            self._proc = await asyncio.to_thread(
                subprocess.Popen,
                command,
                cwd=lib_dir,
                env=env,
                stdout=self._log_file,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if await self._is_up():
                    logger.info("llama-server siap di %s", self.base_url)
                    return
                if self._proc.poll() is not None:
                    raise NotAvailable(
                        f"llama-server berhenti saat start (kode {self._proc.returncode}). "
                        f"Lihat {log_dir / 'llama-server.log'}."
                    )
                await asyncio.sleep(0.5)
            raise NotAvailable(f"llama-server tidak siap dalam {timeout:.0f} detik.")

    async def stop(self) -> bool:
        proc, self._proc = self._proc, None
        if proc is None or proc.poll() is not None:
            return False
        proc.terminate()
        try:
            await asyncio.to_thread(proc.wait, 10)
        except subprocess.TimeoutExpired:  # pragma: no cover
            proc.kill()
        return True

    async def close(self) -> None:
        await self.stop()
        if self._log_file:
            try:
                self._log_file.close()
            except OSError:  # pragma: no cover
                pass
            self._log_file = None
        await self._http.aclose()

    # --- antarmuka LLM ----------------------------------------------------

    async def health(self) -> Health:
        started = self._now_ms()
        if await self._is_up():
            model = ""
            try:
                response = await self._http.get(f"{self.base_url}/v1/models", timeout=5.0)
                if response.status_code == 200:
                    data = response.json()
                    items = data.get("data") or []
                    model = items[0].get("id", "") if items else ""
            except (httpx.HTTPError, ValueError):
                pass
            return Health(
                ok=True,
                detail=f"Server berjalan di {self.base_url}" + (f" (model: {model})" if model else ""),
                latency_ms=round(self._now_ms() - started, 1),
                extra={"running": True, "model": model, "local_models": self.list_local_models()},
            )
        binary = self.find_binary()
        model = self.find_model()
        if binary is None:
            detail = f"Biner llama-server tidak ditemukan di {self.ctx.settings.llama_dir}"
        elif model is None:
            detail = f"Model GGUF tidak ditemukan di {self.ctx.settings.models_dir}"
        else:
            detail = f"Siap dimuat: {model.name} (server belum berjalan)"
        return Health(
            ok=binary is not None and model is not None,
            detail=detail,
            latency_ms=round(self._now_ms() - started, 1),
            extra={"running": False, "binary": str(binary) if binary else "", "model": model.name if model else "",
                   "local_models": self.list_local_models()},
        )

    async def list_models(self) -> list[str]:
        return self.list_local_models()

    async def generate(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: str | None = None,
        json_mode: bool = False,
    ) -> LLMResult:
        payload = {
            "model": model or "local",
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
            # Qwen3 dan model serupa mendukung pensehat opsional; dimatikan agar keluaran berupa JSON.
            "chat_template_kwargs": {"enable_thinking": False},
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        async with self.ctx.resources.acquire("local-llm"):
            await self.ensure_server()
            started = self._now_ms()
            try:
                response = await self._http.post(f"{self.base_url}/v1/chat/completions", json=payload)
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi llama-server: {exc}") from exc
            if response.status_code >= 400:
                body = response.text[:400]
                if response.status_code in (400, 422) and "response_format" in payload:
                    payload.pop("response_format")
                    try:
                        response = await self._http.post(f"{self.base_url}/v1/chat/completions", json=payload)
                    except httpx.HTTPError as exc:  # pragma: no cover
                        raise ProviderError(f"Gagal menghubungi llama-server: {exc}") from exc
                if response.status_code >= 400:
                    raise ProviderError(f"llama-server menolak permintaan ({response.status_code}): {body}")
            latency = self._now_ms() - started
            try:
                data = response.json()
                choice = data["choices"][0]
                text = choice.get("message", {}).get("content") or ""
            except (ValueError, KeyError, IndexError) as exc:
                raise ProviderError(f"Respons llama-server tidak dikenali: {exc}") from exc
            return LLMResult(
                text=text,
                provider=self.key,
                model=data.get("model", model or "local"),
                latency_ms=round(latency, 1),
                usage=data.get("usage", {}) or {},
            )
