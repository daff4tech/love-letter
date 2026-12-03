"""Bus event untuk progres real-time (SSE)."""

from __future__ import annotations

import asyncio
import json
import time
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Event:
    id: int
    type: str
    project_id: str | None
    data: dict[str, Any]
    ts: float = field(default_factory=time.time)

    def to_sse(self) -> str:
        payload = json.dumps({"id": self.id, "type": self.type, "project_id": self.project_id,
                              "ts": self.ts, **self.data}, ensure_ascii=False, default=str)
        return f"id: {self.id}\nevent: {self.type}\ndata: {payload}\n\n"


class EventBus:
    """Pub/sub sederhana di dalam proses.

    Riwayat singkat disimpan agar klien yang baru tersambung (atau tersambung
    ulang dengan ``Last-Event-ID``) bisa mengejar ketertinggalan.
    """

    def __init__(self, history: int = 500, queue_size: int = 200) -> None:
        self._subscribers: set[asyncio.Queue[Event]] = set()
        self._history: deque[Event] = deque(maxlen=history)
        self._seq = 0
        self._queue_size = queue_size

    def publish(self, type_: str, data: dict[str, Any] | None = None, project_id: str | None = None) -> Event:
        self._seq += 1
        event = Event(id=self._seq, type=type_, project_id=project_id, data=data or {})
        self._history.append(event)
        for queue in list(self._subscribers):
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:  # pragma: no cover
                    pass
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:  # pragma: no cover
                pass
        return event

    def history_since(self, last_id: int) -> list[Event]:
        return [e for e in self._history if e.id > last_id]

    async def subscribe(self, last_id: int | None = None) -> AsyncIterator[Event]:
        queue: asyncio.Queue[Event] = asyncio.Queue(maxsize=self._queue_size)
        self._subscribers.add(queue)
        try:
            if last_id:
                for event in self.history_since(last_id):
                    yield event
            while True:
                yield await queue.get()
        finally:
            self._subscribers.discard(queue)

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)


bus = EventBus()
