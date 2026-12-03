"""Adapter LLM Gemini (Google AI Studio).

Status: belum teruji (host tidak terjangkau dari sandbox). Struktur permintaan
mengikuti dokumentasi publik REST Gemini; verifikasikan di mesin Anda.
"""

from __future__ import annotations

import logging

import httpx

from app.services.llm.base import LLMProvider, Message
from app.services.types import Health, LLMResult, NeedsUserInput, ProviderError

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider(LLMProvider):
    key = "gemini"
    name = "Gemini API"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=300.0, write=30.0, pool=5.0))

    async def close(self) -> None:
        await self._http.aclose()

    def base_url(self) -> str:
        from app.models.orm import Provider

        session = self.ctx.session_factory()
        try:
            provider = session.get(Provider, self.key)
            if provider and provider.base_url:
                return provider.base_url.rstrip("/")
        finally:
            session.close()
        return DEFAULT_BASE_URL

    def api_key(self) -> str:
        key = self.ctx.secrets.get(self.key)
        if not key:
            raise NeedsUserInput("API key Gemini belum diatur. Buka API Manager → Gemini → Tambah key.")
        return key

    async def health(self) -> Health:
        started = self._now_ms()
        try:
            key = self.api_key()
        except NeedsUserInput as exc:
            return Health(ok=False, detail=str(exc), extra={"needs_key": True})
        try:
            response = await self._http.get(f"{self.base_url()}/models", params={"key": key}, timeout=15.0)
        except httpx.HTTPError as exc:
            return Health(ok=False, detail=f"Tidak dapat terhubung ke Gemini: {exc}")
        latency = round(self._now_ms() - started, 1)
        if response.status_code == 200:
            try:
                count = len(response.json().get("models") or [])
            except ValueError:
                count = 0
            return Health(ok=True, detail=f"Terhubung ke Gemini ({count} model)", latency_ms=latency)
        if response.status_code in (400, 401, 403):
            return Health(ok=False, detail=f"API key ditolak ({response.status_code})", latency_ms=latency)
        return Health(
            ok=False, detail=f"Respons tidak terduga ({response.status_code}): {response.text[:200]}", latency_ms=latency
        )

    async def list_models(self) -> list[str]:
        response = await self._http.get(f"{self.base_url()}/models", params={"key": self.api_key()}, timeout=20.0)
        if response.status_code >= 400:
            raise ProviderError(f"Gagal mengambil daftar model Gemini ({response.status_code}): {response.text[:200]}")
        models = []
        for item in response.json().get("models") or []:
            methods = item.get("supportedGenerationMethods") or []
            if "generateContent" in methods:
                models.append(str(item.get("name", "")).split("/")[-1])
        return [m for m in models if m]

    async def _resolve_model(self, model: str | None) -> str:
        if model:
            return model
        configured = self.ctx.app_settings.model_id(self.key)
        if configured:
            return configured
        models = await self.list_models()
        if not models:
            raise ProviderError("Gemini tidak mengembalikan model yang mendukung generateContent.")
        flash = [m for m in models if "flash" in m.lower()]
        non_lite = [m for m in flash if "lite" not in m.lower()]
        return (non_lite or flash or models)[0]

    @staticmethod
    def _to_contents(messages: list[Message]) -> tuple[str, list[dict]]:
        system_parts = [m["content"] for m in messages if m.get("role") == "system"]
        contents: list[dict] = []
        for message in messages:
            role = message.get("role")
            if role == "system":
                continue
            gemini_role = "user" if role == "user" else "model"
            text = message.get("content", "")
            if contents and contents[-1]["role"] == gemini_role:
                contents[-1]["parts"][0]["text"] += "\n\n" + text
            else:
                contents.append({"role": gemini_role, "parts": [{"text": text}]})
        return "\n\n".join(system_parts), contents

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
        system_text, contents = self._to_contents(messages)
        body: dict = {
            "contents": contents,
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        if system_text:
            body["systemInstruction"] = {"parts": [{"text": system_text}]}
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        url = f"{self.base_url()}/models/{model_id}:generateContent"
        async with self.ctx.resources.acquire("api:gemini"):
            started = self._now_ms()
            try:
                response = await self._http.post(url, params={"key": self.api_key()}, json=body)
            except httpx.HTTPError as exc:
                raise ProviderError(f"Gagal menghubungi Gemini: {exc}") from exc
            latency = self._now_ms() - started
        if response.status_code >= 400:
            raise ProviderError(f"Gemini menolak permintaan ({response.status_code}): {response.text[:400]}")
        try:
            data = response.json()
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(part.get("text", "") for part in parts)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"Respons Gemini tidak dikenali: {exc}") from exc
        usage = data.get("usageMetadata") or {}
        return LLMResult(
            text=text,
            provider=self.key,
            model=model_id,
            latency_ms=round(latency, 1),
            usage={
                "prompt_tokens": usage.get("promptTokenCount"),
                "completion_tokens": usage.get("candidatesTokenCount"),
                "total_tokens": usage.get("totalTokenCount"),
            },
        )
