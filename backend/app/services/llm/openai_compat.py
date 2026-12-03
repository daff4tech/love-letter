"""Adapter LLM untuk endpoint OpenAI-compatible (Groq, OpenAI, Together, Cloudflare, Ollama)."""

from __future__ import annotations

import logging

import httpx

from app.services.llm.base import LLMProvider, Message
from app.services.types import Health, LLMResult, NeedsUserInput, ProviderError

logger = logging.getLogger(__name__)


class OpenAICompatProvider(LLMProvider):
    def __init__(
        self,
        ctx,
        *,
        key: str,
        name: str,
        provider_key: str,
        default_base_url: str,
        requires_key: bool = True,
    ) -> None:
        super().__init__(ctx)
        self.key = key
        self.name = name
        self.provider_key = provider_key
        self.default_base_url = default_base_url
        self.requires_key = requires_key
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=300.0, write=30.0, pool=5.0))

    async def close(self) -> None:
        await self._http.aclose()

    # --- konfigurasi ------------------------------------------------------

    def base_url(self) -> str:
        url = self.default_base_url
        if self.key == "ollama":
            url = self.ctx.app_settings.get("ollama_url", url) or url
        else:
            from app.models.orm import Provider

            session = self.ctx.session_factory()
            try:
                provider = session.get(Provider, self.provider_key)
                if provider and provider.base_url:
                    url = provider.base_url
            finally:
                session.close()
        if "{account_id}" in url:
            account_id = self.ctx.app_settings.get("cloudflare_account_id", "")
            if not account_id:
                raise NeedsUserInput("Account ID Cloudflare belum diisi di API Manager.")
            url = url.replace("{account_id}", account_id)
        return url.rstrip("/")

    def api_key(self) -> str:
        if not self.requires_key:
            return ""
        key = self.ctx.secrets.get(self.provider_key)
        if not key:
            raise NeedsUserInput(
                f"API key untuk {self.name} belum diatur. Buka API Manager → {self.name} → Tambah key."
            )
        return key

    def _headers(self) -> dict[str, str]:
        key = self.api_key()
        return {"Authorization": f"Bearer {key}"} if key else {}

    async def _resolve_model(self, model: str | None) -> str:
        if model:
            return model
        configured = self.ctx.app_settings.model_id(self.key)
        if configured:
            return configured
        models = await self.list_models()
        if not models:
            raise ProviderError(f"{self.name} tidak mengembalikan daftar model; isi ID model di Settings.")
        return models[0]

    # --- antarmuka LLM ----------------------------------------------------

    async def health(self) -> Health:
        started = self._now_ms()
        try:
            url = self.base_url()
            key = self.api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        try:
            response = await self._http.get(f"{url}/models", headers=headers, timeout=15.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke {url}: {exc}")
        latency = round(self._now_ms() - started, 1)
        if response.status_code == 200:
            try:
                count = len(response.json().get("data") or [])
            except ValueError:
                count = 0
            return Health(ok=True, detail=f"Terhubung ke {url} ({count} model)", latency_ms=latency)
        if response.status_code in (401, 403):
            return Health(ok=False, detail=f"API key ditolak ({response.status_code})", latency_ms=latency)
        return Health(
            ok=False,
            detail=f"Respons tidak erwart ({response.status_code}): {response.text[:200]}",
            latency_ms=latency,
        )

    async def list_models(self) -> list[str]:
        response = await self._http.get(f"{self.base_url()}/models", headers=self._headers(), timeout=20.0)
        if response.status_code >= 400:
            raise ProviderError(f"Gagal mengambil daftar model ({response.status_code}): {response.text[:200]}")
        data = response.json()
        return [item.get("id", "") for item in (data.get("data") or []) if item.get("id")]

    async def generate(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: str | None = None,
        json_mode: bool = False,
    ) -> LLMResult:
        model_id = await self._resolve_model(model)
        payload: dict = {
            "model": model_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = self._headers()
        url = f"{self.base_url()}/chat/completions"
        async with self.ctx.resources.acquire(f"api:{self.provider_key}"):
            started = self._now_ms()
            try:
                response = await self._http.post(url, headers=headers, json=payload)
                if response.status_code in (400, 422) and "response_format" in payload:
                    payload.pop("response_format")
                    response = await self._http.post(url, headers=headers, json=payload)
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi {self.name}: {exc}") from exc
            latency = self._now_ms() - started
        if response.status_code >= 400:
            raise ProviderError(f"{self.name} menolak permintaan ({response.status_code}): {response.text[:400]}")
        try:
            data = response.json()
            text = data["choices"][0]["message"].get("content") or ""
        except (ValueError, KeyError, IndexError) as exc:
            raise ProviderError(f"Respons {self.name} tidak dikenali: {exc}") from exc
        return LLMResult(
            text=text,
            provider=self.key,
            model=data.get("model", model_id),
            latency_ms=round(latency, 1),
            usage=data.get("usage", {}) or {},
        )
