"""Antarmuka internal LLM. Semua adapter LLM mengimplementasikan kelas ini."""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ValidationError

from app.services.llm.json_utils import (
    JSONExtractionError,
    describe_schema,
    extract_json,
    format_validation_error,
    schema_example,
    validate,
)
from app.services.types import Health, LLMResult

logger = logging.getLogger(__name__)

Message = dict[str, str]


class LLMProvider(ABC):
    key: str = ""
    name: str = ""
    category: str = "llm"

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    # --- wajib diimplementasikan adapter ---------------------------------

    @abstractmethod
    async def health(self) -> Health:
        ...

    @abstractmethod
    async def generate(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: str | None = None,
        json_mode: bool = False,
    ) -> LLMResult:
        ...

    # --- opsional ---------------------------------------------------------

    async def list_models(self) -> list[str]:
        return []

    async def close(self) -> None:  # pragma: no cover - default tidak melakukan apa-apa
        return None

    # --- keluaran terstruktur --------------------------------------------

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
        temperature: float = 0.5,
        max_tokens: int = 1200,
        max_attempts: int = 3,
        model: str | None = None,
    ) -> tuple[BaseModel, LLMResult]:
        """Minta JSON sesuai skema, validasi, dan perbaiki bila perlu."""
        template = json.dumps(schema_example(schema), ensure_ascii=False, indent=1)
        system_prompt = (
            f"{system.strip()}\n\n"
            "Reply with ONE JSON object only. No markdown, no code fence, no explanation.\n"
            "Fields:\n"
            f"{describe_schema(schema)}\n"
            "The JSON must have exactly this structure (replace the example values):\n"
            f"{template}"
        )
        messages: list[Message] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user},
        ]
        last_error: str = ""
        result: LLMResult | None = None
        for attempt in range(1, max_attempts + 1):
            result = await self.generate(
                messages,
                temperature=temperature if attempt == 1 else min(0.3, temperature),
                max_tokens=max_tokens,
                model=model,
                json_mode=True,
            )
            try:
                data = extract_json(result.text)
                parsed = validate(schema, data)
                result.parsed = parsed
                result.attempts = attempt
                return parsed, result
            except (ValidationError, JSONExtractionError) as exc:
                last_error = format_validation_error(exc)
                logger.warning("LLM %s: keluaran tidak valid (percobaan %d): %s", self.key, attempt, last_error)
                if attempt == max_attempts:
                    break
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user},
                    {"role": "assistant", "content": result.text[:3000]},
                    {
                        "role": "user",
                        "content": (
                            "That answer was not valid JSON for the required structure. "
                            f"Problems: {last_error}. Return the corrected JSON object only."
                        ),
                    },
                ]
        from app.services.types import ProviderError

        snippet = (result.text or "")[:300] if result else ""
        raise ProviderError(
            f"LLM '{self.key}' tidak menghasilkan JSON valid setelah {max_attempts} percobaan: {last_error}. "
            f"Keluaran terakhir: {snippet!r}"
        )

    # --- utilitas ---------------------------------------------------------

    @staticmethod
    def _now_ms() -> float:
        return time.perf_counter() * 1000.0
