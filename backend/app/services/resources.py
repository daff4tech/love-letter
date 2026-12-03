"""Manajemen resource: membatasi pemakaian model lokal dan API secara bersamaan."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

DEFAULT_CAPACITY = {
    "local-llm": 1,      # satu inferensi LLM lokal pada satu waktu (RAM 3 GB)
    "local-audio": 1,    # TTS / STT / synth
    "local-gpu": 1,      # ComfyUI / model video
    "local-cpu": 2,      # render gambar, encode
    "api": 4,
}


class ResourceManager:
    def __init__(self, capacities: dict[str, int] | None = None) -> None:
        self._capacities: dict[str, int] = dict(DEFAULT_CAPACITY)
        if capacities:
            self._capacities.update(capacities)
        self._semaphores: dict[str, asyncio.Semaphore] = {}
        self._in_use: dict[str, int] = {}
        self._waiting: dict[str, int] = {}

    def _sem(self, name: str) -> asyncio.Semaphore:
        sem = self._semaphores.get(name)
        if sem is None:
            sem = asyncio.Semaphore(self._capacities.get(name, 1))
            self._semaphores[name] = sem
            self._in_use[name] = 0
            self._waiting[name] = 0
        return sem

    def capacity(self, name: str) -> int:
        return self._capacities.get(name, 1)

    def set_capacity(self, name: str, value: int) -> None:
        value = max(1, int(value))
        self._capacities[name] = value
        sem = self._semaphores.pop(name, None)
        if sem is not None:
            # Ganti semaphore; pemegang lama akan melepas ke semaphore lama.
            self._semaphores[name] = asyncio.Semaphore(value)
            self._in_use[name] = 0
            self._waiting[name] = 0

    @asynccontextmanager
    async def acquire(self, *names: str) -> AsyncIterator[None]:
        """Akuisisi beberapa resource sekaligus (urutan tetap agar bebas deadlock)."""
        ordered = sorted(set(names))
        acquired: list[str] = []
        try:
            for name in ordered:
                sem = self._sem(name)
                self._waiting[name] = self._waiting.get(name, 0) + 1
                try:
                    await sem.acquire()
                finally:
                    self._waiting[name] = max(0, self._waiting.get(name, 1) - 1)
                acquired.append(name)
                self._in_use[name] = self._in_use.get(name, 0) + 1
            yield
        finally:
            for name in reversed(acquired):
                self._in_use[name] = max(0, self._in_use.get(name, 1) - 1)
                self._semaphores[name].release()

    def snapshot(self) -> dict[str, dict[str, int]]:
        names = set(self._capacities) | set(self._semaphores)
        return {
            name: {
                "capacity": self._capacities.get(name, 1),
                "in_use": self._in_use.get(name, 0),
                "waiting": self._waiting.get(name, 0),
            }
            for name in sorted(names)
        }
