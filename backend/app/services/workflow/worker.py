"""Worker asyncio: mengambil job dari tabel ``jobs`` dan menyerahkannya ke workflow engine."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy import update

from app.core.events import bus
from app.models.orm import Job, JobStatus, utcnow
from app.services.workflow.engine import WorkflowEngine

logger = logging.getLogger(__name__)


class Worker:
    def __init__(self, ctx: Any, engine: WorkflowEngine) -> None:
        self.ctx = ctx
        self.engine = engine
        self._task: asyncio.Task | None = None
        self._wake = asyncio.Event()
        self._running = False
        self._tasks: dict[str, asyncio.Task] = {}
        self._busy_projects: set[str] = set()

    @property
    def running(self) -> bool:
        return self._running

    @property
    def active_jobs(self) -> list[str]:
        return list(self._tasks)

    async def start(self) -> None:
        if self._task is not None:
            return
        self._running = True
        self._recover()
        self._task = asyncio.create_task(self._loop(), name="d4ai-worker")

    async def stop(self) -> None:
        self._running = False
        self._wake.set()
        if self._task is not None:
            try:
                await asyncio.wait_for(self._task, timeout=10)
            except (asyncio.TimeoutError, asyncio.CancelledError):  # pragma: no cover
                self._task.cancel()
            self._task = None
        for task in list(self._tasks.values()):
            task.cancel()
        self._tasks.clear()
        self._busy_projects.clear()

    def notify(self) -> None:
        """Bangunkan worker (dipanggil setelah job baru dibuat)."""
        self._wake.set()

    def _recover(self) -> None:
        """Job yang tertinggal ``Running`` (proses sebelumnya mati) dikembalikan ke Pending."""
        db = self.ctx.session_factory()
        try:
            stuck = db.query(Job).filter(Job.status == JobStatus.RUNNING).all()
            for job in stuck:
                job.status = JobStatus.PENDING
                job.message = "Dijadwalkan ulang setelah restart"
            db.commit()
        finally:
            db.close()

    def _claim(self) -> str | None:
        db = self.ctx.session_factory()
        try:
            candidates = (
                db.query(Job)
                .filter(Job.status == JobStatus.PENDING)
                .order_by(Job.priority.desc(), Job.created_at)
                .limit(50)
                .all()
            )
            for job in candidates:
                if job.project_id and job.project_id in self._busy_projects:
                    continue
                result = db.execute(
                    update(Job)
                    .where(Job.id == job.id, Job.status == JobStatus.PENDING)
                    .values(status=JobStatus.RUNNING, started_at=utcnow(), attempts=Job.attempts + 1)
                )
                if result.rowcount == 1:
                    db.commit()
                    if job.project_id:
                        self._busy_projects.add(job.project_id)
                    bus.publish("job.updated", {"job_id": job.id, "kind": job.kind, "stage": job.stage_key,
                                                "status": JobStatus.RUNNING}, job.project_id)
                    return job.id
            return None
        finally:
            db.close()

    async def _loop(self) -> None:
        concurrency = max(1, int(self.ctx.settings.worker_concurrency))
        while self._running:
            # Bersihkan task yang selesai
            for job_id, task in list(self._tasks.items()):
                if task.done():
                    self._tasks.pop(job_id, None)
                    self._release(job_id)
            if len(self._tasks) < concurrency:
                job_id = self._claim()
                if job_id is not None:
                    self._tasks[job_id] = asyncio.create_task(self._run(job_id))
                    continue
            self._wake.clear()
            timeout = self.ctx.settings.reconcile_interval
            if self._tasks:
                try:
                    await asyncio.wait(
                        list(self._tasks.values()), timeout=timeout, return_when=asyncio.FIRST_COMPLETED
                    )
                except asyncio.CancelledError:  # pragma: no cover
                    break
            else:
                try:
                    await asyncio.wait_for(self._wake.wait(), timeout=timeout)
                except asyncio.TimeoutError:
                    pass
                except asyncio.CancelledError:  # pragma: no cover
                    break

    def _release(self, job_id: str) -> None:
        db = self.ctx.session_factory()
        try:
            job = db.get(Job, job_id)
            if job is not None and job.project_id:
                self._busy_projects.discard(job.project_id)
        finally:
            db.close()

    async def _run(self, job_id: str) -> None:
        try:
            await self.engine.process(job_id)
        except asyncio.CancelledError:  # pragma: no cover
            raise
        except Exception:  # noqa: BLE001 - worker harus tetap hidup
            logger.exception("Worker gagal memproses job %s", job_id)
