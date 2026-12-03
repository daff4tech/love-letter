"""Workflow engine: menjalankan tahap secara berurutan dengan review, auto-fix, dan pembatalan."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.core.events import bus
from app.models.orm import AgentRun, Job, JobStatus, Project, Scene, StageStatus, WorkflowRun, utcnow
from app.services.agents import SCENE_STAGES, agent_for_stage
from app.services.agents.base import AgentRunContext
from app.services.project_service import (
    ensure_stages,
    latest_data,
    mark_stale,
    record_scene_regen,
    save_version,
    stage_map,
)
from app.services.types import NeedsUserInput, NotAvailable, ProviderError
from app.services.workflow.stages import USER_STAGES, stage_def, stage_range

logger = logging.getLogger(__name__)


class Cancelled(RuntimeError):
    """Workflow dibatalkan oleh pengguna."""


def _job_event(job: Job) -> dict[str, Any]:
    return {
        "job_id": job.id,
        "kind": job.kind,
        "stage": job.stage_key,
        "status": job.status,
        "progress": job.progress,
        "message": job.message,
        "error": job.error,
    }


class WorkflowEngine:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self._cancelled: set[str] = set()
        self._active: dict[str, str] = {}

    # --- pembatalan --------------------------------------------------------

    def is_cancelled(self, project_id: str) -> bool:
        return project_id in self._cancelled

    def _check_cancel(self, project_id: str) -> None:
        if project_id in self._cancelled:
            raise Cancelled("Dibatalkan oleh pengguna.")

    def active_workflow_id(self, project_id: str) -> str | None:
        return self._active.get(project_id)

    # --- antrean -------------------------------------------------------------

    def _enqueue(
        self, db: Session, *, project_id: str, kind: str, stage_key: str | None, payload: dict[str, Any], priority: int = 0
    ) -> Job:
        self._cancelled.discard(project_id)
        job = Job(
            project_id=project_id, kind=kind, stage_key=stage_key, payload=payload,
            status=JobStatus.PENDING, priority=priority,
        )
        db.add(job)
        db.commit()
        bus.publish("job.created", _job_event(job), project_id)
        return job

    def start_workflow(
        self,
        db: Session,
        project_id: str,
        *,
        from_stage: str | None = None,
        to_stage: str | None = None,
        review: bool = False,
        auto_fix: bool = False,
        options: dict[str, Any] | None = None,
        force: bool = False,
    ) -> tuple[WorkflowRun, Job]:
        project = db.get(Project, project_id)
        if project is None:
            raise ProviderError("Proyek tidak ditemukan.")
        ensure_stages(db, project)
        keys = stage_range(from_stage, to_stage)
        workflow = WorkflowRun(
            project_id=project_id,
            from_stage=keys[0],
            to_stage=keys[-1],
            review=bool(review),
            auto_fix=bool(auto_fix),
            options=dict(options or {}),
            status="active",
        )
        db.add(workflow)
        db.commit()
        job = self._enqueue(
            db,
            project_id=project_id,
            kind="workflow",
            stage_key=keys[0],
            payload={
                "workflow_id": workflow.id,
                "stages": keys,
                "explicit_from": from_stage is not None,
                "force": bool(force),
            },
            priority=10,
        )
        bus.publish(
            "workflow.updated",
            {"workflow_id": workflow.id, "status": "active", "stages": keys},
            project_id,
        )
        return workflow, job

    def continue_workflow(self, db: Session, project_id: str) -> tuple[WorkflowRun, Job]:
        """Lanjutkan workflow yang berhenti (menunggu review atau input pengguna)."""
        workflow = (
            db.query(WorkflowRun)
            .filter(WorkflowRun.project_id == project_id, WorkflowRun.status == "waiting_user")
            .order_by(WorkflowRun.created_at.desc())
            .first()
        )
        if workflow is None:
            raise ProviderError("Tidak ada workflow yang menunggu untuk dilanjutkan.")
        project = db.get(Project, project_id)
        if project is None:  # pragma: no cover
            raise ProviderError("Proyek tidak ditemukan.")
        ensure_stages(db, project)
        stages = stage_map(db, project_id)
        keys = stage_range(workflow.from_stage, workflow.to_stage)
        remaining = [key for key in keys if stages[key].status != StageStatus.COMPLETED]
        if not remaining:
            remaining = [workflow.to_stage]
        workflow.status = "active"
        workflow.message = ""
        db.commit()
        job = self._enqueue(
            db,
            project_id=project_id,
            kind="workflow",
            stage_key=remaining[0],
            payload={
                "workflow_id": workflow.id,
                "stages": remaining,
                "explicit_from": True,
                "force": True,
            },
            priority=10,
        )
        bus.publish(
            "workflow.updated",
            {"workflow_id": workflow.id, "status": "active", "stages": remaining},
            project_id,
        )
        return workflow, job

    def enqueue_stage(self, db: Session, project_id: str, stage_key: str, options: dict[str, Any] | None = None) -> Job:
        if db.get(Project, project_id) is None:
            raise ProviderError("Proyek tidak ditemukan.")
        stage_def(stage_key)  # memvalidasi kunci tahap
        return self._enqueue(
            db, project_id=project_id, kind="stage", stage_key=stage_key,
            payload={"stage_key": stage_key, "options": dict(options or {})}, priority=5,
        )

    def enqueue_scene(
        self,
        db: Session,
        project_id: str,
        scene_id: str,
        stage_key: str,
        overrides: dict[str, Any] | None = None,
        *,
        chain: bool = True,
        rerun_edit: bool = True,
    ) -> Job:
        if stage_key not in SCENE_STAGES:
            raise ProviderError(f"Tahap '{stage_key}' tidak mendukung regenerasi per scene.")
        scene = db.get(Scene, scene_id)
        if scene is None or scene.project_id != project_id:
            raise ProviderError("Scene tidak ditemukan pada proyek ini.")
        return self._enqueue(
            db, project_id=project_id, kind="scene_asset", stage_key=stage_key,
            payload={
                "stage_key": stage_key,
                "scene_id": scene_id,
                "overrides": dict(overrides or {}),
                "chain": bool(chain),
                "rerun_edit": bool(rerun_edit),
            },
            priority=5,
        )

    def cancel(self, db: Session, project_id: str) -> dict[str, int]:
        self._cancelled.add(project_id)
        # Job yang menunggu persetujuan tidak bisa dilanjutkan lagi setelah workflow
        # dibatalkan, jadi ikut dibatalkan agar tidak menggantung di daftar job.
        jobs = (
            db.query(Job)
            .filter(
                Job.project_id == project_id,
                Job.status.in_([JobStatus.PENDING, JobStatus.WAITING_USER]),
            )
            .all()
        )
        for job in jobs:
            job.status = JobStatus.CANCELLED
            job.finished_at = utcnow()
            bus.publish("job.updated", _job_event(job), project_id)
        runs = (
            db.query(WorkflowRun)
            .filter(WorkflowRun.project_id == project_id, WorkflowRun.status.in_(["active", "waiting_user"]))
            .all()
        )
        for run in runs:
            run.status = "cancelled"
            run.message = "Dibatalkan oleh pengguna."
            bus.publish("workflow.updated", {"workflow_id": run.id, "status": "cancelled"}, project_id)
        db.commit()
        return {"jobs": len(jobs), "workflows": len(runs)}

    # --- eksekusi job --------------------------------------------------------

    async def process(self, job_id: str) -> None:
        db: Session = self.ctx.session_factory()
        try:
            job = db.get(Job, job_id)
            if job is None or job.status != JobStatus.RUNNING:
                return
            project_id = job.project_id
            try:
                if job.kind == "workflow":
                    result = await self._run_workflow(db, job)
                elif job.kind == "stage":
                    result = await self._run_stage_job(db, job)
                elif job.kind == "scene_asset":
                    result = await self._run_scene_job(db, job)
                else:
                    raise ProviderError(f"Jenis job tidak dikenal: {job.kind}")
                job.status = JobStatus.COMPLETED
                job.result = result or {}
                job.progress = 1.0
                job.error = None
            except Cancelled:
                db.rollback()
                job = db.get(Job, job_id)
                if job is not None:
                    job.status = JobStatus.CANCELLED
                    job.message = "Dibatalkan oleh pengguna."
            except NeedsUserInput as exc:
                db.rollback()
                job = db.get(Job, job_id)
                if job is not None:
                    job.status = JobStatus.WAITING_USER
                    job.message = str(exc)
            except Exception as exc:  # noqa: BLE001 - job tidak boleh mematikan worker
                logger.exception("Job %s gagal", job_id)
                db.rollback()
                job = db.get(Job, job_id)
                if job is not None:
                    job.status = JobStatus.FAILED
                    job.error = str(exc)[:2000]
                    job.message = "Gagal"
            if job is not None:
                job.finished_at = utcnow()
                db.commit()
                bus.publish("job.updated", _job_event(job), project_id)
        finally:
            db.close()

    async def _run_stage_job(self, db: Session, job: Job) -> dict[str, Any]:
        payload = job.payload or {}
        project = db.get(Project, job.project_id)
        if project is None:
            raise ProviderError("Proyek tidak ditemukan.")
        key = payload.get("stage_key")
        await self._run_stage(db, project, key, payload.get("options") or {}, job=job)
        return {"stage": key}

    async def _run_scene_job(self, db: Session, job: Job) -> dict[str, Any]:
        payload = job.payload or {}
        project = db.get(Project, job.project_id)
        if project is None:
            raise ProviderError("Proyek tidak ditemukan.")
        stage_key = payload.get("stage_key")
        scene = db.get(Scene, payload.get("scene_id"))
        if scene is None or scene.project_id != project.id:
            raise ProviderError("Scene tidak ditemukan pada proyek ini.")
        if stage_key not in SCENE_STAGES:
            raise ProviderError(f"Tahap '{stage_key}' tidak mendukung regenerasi per scene.")
        result = await self._run_scene(db, project, scene, stage_key, payload.get("overrides") or {}, job=job)
        chained: list[str] = []
        if stage_key == "images" and payload.get("chain", True):
            chained.append("animation")
        if payload.get("rerun_edit", True):
            chained += ["edit", "qc"]
        for key in chained:
            await self._run_stage(db, project, key, {}, job=job)
        return {"scene_id": scene.id, "stage": stage_key, "result": result, "chained": chained}

    async def _run_workflow(self, db: Session, job: Job) -> dict[str, Any]:
        payload = job.payload or {}
        project = db.get(Project, job.project_id)
        if project is None:
            raise ProviderError("Proyek tidak ditemukan.")
        workflow = db.get(WorkflowRun, payload.get("workflow_id"))
        if workflow is None:
            raise ProviderError("Workflow tidak ditemukan.")
        ensure_stages(db, project)
        keys = list(payload.get("stages") or stage_range(workflow.from_stage, workflow.to_stage))
        if not payload.get("force") and not payload.get("explicit_from"):
            stages = stage_map(db, project.id)
            pending = [key for key in keys if stages[key].status != StageStatus.COMPLETED]
            keys = pending or keys[-1:]
        workflow.status = "active"
        workflow.message = ""
        project.status = "running"
        db.commit()
        bus.publish(
            "workflow.updated",
            {"workflow_id": workflow.id, "status": "active", "stages": keys},
            project.id,
        )
        self._active[project.id] = workflow.id
        try:
            for index, key in enumerate(keys):
                self._check_cancel(project.id)
                job.progress = round(index / len(keys), 3)
                job.message = f"Tahap {index + 1}/{len(keys)}: {stage_def(key).name}"
                db.commit()
                bus.publish("job.updated", _job_event(job), project.id)
                try:
                    outcome = await self._run_stage(
                        db, project, key, workflow.options, job=job, workflow=workflow
                    )
                except NeedsUserInput as exc:
                    # Pembatalan yang masuk saat tahap berjalan harus menang atas jeda review,
                    # supaya workflow yang sudah dibatalkan tidak hidup lagi sebagai waiting_user.
                    self._check_cancel(project.id)
                    self._pause(db, workflow, project, key, str(exc))
                    raise
                if outcome == "waiting_review":
                    self._check_cancel(project.id)
                    self._pause(
                        db, workflow, project, key,
                        f"Menunggu persetujuan untuk tahap {stage_def(key).name}.",
                    )
                    raise NeedsUserInput(f"Menunggu persetujuan untuk tahap {stage_def(key).name}.")
            if workflow.auto_fix and "qc" in keys:
                outcome = await self._auto_fix(db, project, workflow, job)
                if outcome == "waiting_user":
                    message = "QC masih menemukan masalah setelah perbaikan otomatis."
                    self._check_cancel(project.id)
                    self._pause(db, workflow, project, "qc", message)
                    raise NeedsUserInput(message)
            workflow.status = "done"
            workflow.message = "Workflow selesai."
            project.status = "completed"
            db.commit()
            bus.publish(
                "workflow.updated",
                {"workflow_id": workflow.id, "status": "done", "stages": keys},
                project.id,
            )
            return {"workflow_id": workflow.id, "status": "done", "stages": keys}
        except Cancelled:
            workflow.status = "cancelled"
            workflow.message = "Dibatalkan oleh pengguna."
            project.status = "draft"
            db.commit()
            bus.publish("workflow.updated", {"workflow_id": workflow.id, "status": "cancelled"}, project.id)
            raise
        except NeedsUserInput:
            raise
        except Exception as exc:
            workflow.status = "failed"
            workflow.message = str(exc)[:500]
            project.status = "failed"
            db.commit()
            bus.publish(
                "workflow.updated",
                {"workflow_id": workflow.id, "status": "failed", "message": workflow.message},
                project.id,
            )
            raise
        finally:
            self._active.pop(project.id, None)

    def _pause(self, db: Session, workflow: WorkflowRun, project: Project, key: str, message: str) -> None:
        workflow.status = "waiting_user"
        workflow.message = message
        project.status = "waiting_user"
        db.commit()
        bus.publish(
            "workflow.updated",
            {"workflow_id": workflow.id, "status": "waiting_user", "stage": key, "message": message},
            project.id,
        )

    # --- tahap ---------------------------------------------------------------

    def _user_stage(self, db: Session, project: Project, key: str, stage: Any) -> str:
        if key == "idea" and not (project.idea or "").strip():
            stage.status = StageStatus.WAITING_USER
            db.commit()
            bus.publish("stage.updated", {"stage": key, "status": "waiting_user"}, project.id)
            raise NeedsUserInput("Masukkan ide cerita terlebih dahulu (tahap Ide).")
        if not latest_data(db, project.id, key):
            if key == "create_project":
                data = {"name": project.name, "description": project.description, "language": project.language}
            else:
                data = {"idea": project.idea}
            save_version(db, project.id, key, data, note="Diisi pengguna", created_by="user")
        else:
            stage.status = StageStatus.COMPLETED
            stage.error = None
            db.commit()
            bus.publish("stage.updated", {"stage": key, "status": "completed"}, project.id)
        return "completed"

    def _finish_run(self, db: Session, run: AgentRun, stage: Any, status: str, *, error: str = "") -> None:
        run.status = status
        run.error = error[:2000] or None
        run.finished_at = utcnow()
        if stage is not None:
            stage.status = {
                JobStatus.FAILED: StageStatus.FAILED,
                JobStatus.CANCELLED: StageStatus.CANCELLED,
                JobStatus.WAITING_USER: StageStatus.WAITING_USER,
            }.get(status, StageStatus.FAILED)
            stage.error = error[:2000] or None
        db.commit()
        bus.publish(
            "agent.finished",
            {"run_id": run.id, "agent": run.agent_key, "agent_name": run.agent_name, "stage": run.stage_key,
             "status": status, "error": error[:500]},
            run.project_id,
        )
        if stage is not None:
            bus.publish(
                "stage.updated",
                {"stage": run.stage_key, "status": stage.status, "error": error[:500]},
                run.project_id,
            )

    async def _run_stage(
        self,
        db: Session,
        project: Project,
        key: str,
        options: dict[str, Any] | None,
        *,
        job: Job | None = None,
        workflow: WorkflowRun | None = None,
    ) -> str:
        definition = stage_def(key)
        ensure_stages(db, project)
        stage = stage_map(db, project.id)[key]
        if key in USER_STAGES:
            return self._user_stage(db, project, key, stage)
        agent = agent_for_stage(key)
        settings = self.ctx.app_settings.all(db)
        max_attempts = max(1, int(self.ctx.settings.job_max_attempts))
        for attempt in range(1, max_attempts + 1):
            self._check_cancel(project.id)
            run = AgentRun(
                project_id=project.id,
                stage_key=key,
                agent_key=agent.key,
                agent_name=agent.name,
                status=JobStatus.RUNNING,
                input=dict(options or {}),
                attempt=attempt,
                job_id=job.id if job else None,
                started_at=utcnow(),
            )
            db.add(run)
            stage.status = StageStatus.RUNNING
            stage.error = None
            db.commit()
            bus.publish(
                "stage.updated",
                {"stage": key, "status": "running", "agent": agent.key, "attempt": attempt},
                project.id,
            )
            bus.publish(
                "agent.started",
                {"run_id": run.id, "agent": agent.key, "agent_name": agent.name, "stage": key,
                 "attempt": attempt},
                project.id,
            )
            arc = AgentRunContext(ctx=self.ctx, db=db, project=project, run=run, settings=settings, job=job)
            try:
                data = await agent.execute(arc)
            except (NeedsUserInput, Cancelled) as exc:
                self._finish_run(
                    db, run, stage,
                    JobStatus.WAITING_USER if isinstance(exc, NeedsUserInput) else JobStatus.CANCELLED,
                    error=str(exc),
                )
                raise
            except Exception as exc:  # noqa: BLE001
                retry = not isinstance(exc, NotAvailable) and attempt < max_attempts
                self._finish_run(db, run, stage, JobStatus.FAILED, error=str(exc))
                if not retry:
                    raise
                delay = min(10.0, 1.5 * attempt)
                arc.log(f"Percobaan {attempt} gagal: {exc}. Mengulang dalam {delay:.1f} dtk.", level="warning")
                await asyncio.sleep(delay)
                continue
            note = str((options or {}).get("note") or f"Dijalankan oleh {agent.name}")
            save_version(db, project.id, key, data, note=note, created_by="agent", agent_run_id=run.id)
            run.status = JobStatus.COMPLETED
            run.output = data if isinstance(data, dict) else {"value": data}
            run.finished_at = utcnow()
            if workflow is not None and workflow.review:
                stage.needs_approval = True
            db.commit()
            bus.publish(
                "agent.finished",
                {"run_id": run.id, "agent": agent.key, "agent_name": agent.name, "stage": key,
                 "status": JobStatus.COMPLETED},
                project.id,
            )
            bus.publish(
                "stage.updated",
                {"stage": key, "status": "completed", "needs_approval": bool(stage.needs_approval)},
                project.id,
            )
            if workflow is not None and workflow.review:
                return "waiting_review"
            return "completed"
        raise ProviderError(f"Tahap {definition.name} gagal.")  # pragma: no cover

    async def _run_scene(
        self,
        db: Session,
        project: Project,
        scene: Scene,
        stage_key: str,
        overrides: dict[str, Any],
        *,
        job: Job | None = None,
    ) -> dict[str, Any]:
        agent = agent_for_stage(stage_key)
        settings = self.ctx.app_settings.all(db)
        run = AgentRun(
            project_id=project.id,
            stage_key=stage_key,
            agent_key=agent.key,
            agent_name=agent.name,
            status=JobStatus.RUNNING,
            input={"scene_id": scene.id, **overrides},
            job_id=job.id if job else None,
            started_at=utcnow(),
        )
        db.add(run)
        db.commit()
        bus.publish(
            "agent.started",
            {"run_id": run.id, "agent": agent.key, "agent_name": agent.name, "stage": stage_key,
             "scene_id": scene.id},
            project.id,
        )
        arc = AgentRunContext(ctx=self.ctx, db=db, project=project, run=run, settings=settings, job=job)
        try:
            result = await agent.run_scene(arc, scene, overrides)
        except (NeedsUserInput, Cancelled) as exc:
            self._finish_run(
                db, run, None,
                JobStatus.WAITING_USER if isinstance(exc, NeedsUserInput) else JobStatus.CANCELLED,
                error=str(exc),
            )
            raise
        except Exception as exc:  # noqa: BLE001
            self._finish_run(db, run, None, JobStatus.FAILED, error=str(exc))
            raise
        record_scene_regen(
            db, project.id, stage_key, scene.id, result,
            note=f"Regenerasi scene {scene.order_index + 1} oleh {agent.name}",
        )
        mark_stale(db, project.id, stage_key)
        run.status = JobStatus.COMPLETED
        run.output = result
        run.finished_at = utcnow()
        db.commit()
        bus.publish(
            "agent.finished",
            {"run_id": run.id, "agent": agent.key, "agent_name": agent.name, "stage": stage_key,
             "scene_id": scene.id, "status": JobStatus.COMPLETED},
            project.id,
        )
        return result

    async def _auto_fix(self, db: Session, project: Project, workflow: WorkflowRun, job: Job) -> str:
        options = dict(workflow.options or {})
        if options.get("auto_fix_round"):
            return "done"
        qc = latest_data(db, project.id, "qc")
        if not qc or (qc.get("passed") and not qc.get("regenerate")):
            return "done"
        seen: set[tuple[str, str]] = set()
        items: list[dict[str, Any]] = []
        for item in qc.get("regenerate") or []:
            pair = (str(item.get("stage")), str(item.get("scene_id")))
            if pair[0] in SCENE_STAGES and pair[1] and pair not in seen:
                seen.add(pair)
                items.append(item)
        if not items:
            return "waiting_user"
        options["auto_fix_round"] = 1
        workflow.options = options
        db.commit()
        for item in items:
            scene = db.get(Scene, item.get("scene_id"))
            if scene is None or scene.project_id != project.id:
                continue
            await self._run_scene(db, project, scene, str(item["stage"]), {}, job=job)
            if item["stage"] == "images":
                await self._run_scene(db, project, scene, "animation", {}, job=job)
        for key in ("edit", "qc"):
            await self._run_stage(db, project, key, workflow.options, job=job)
        qc = latest_data(db, project.id, "qc")
        return "done" if qc and qc.get("passed") else "waiting_user"
