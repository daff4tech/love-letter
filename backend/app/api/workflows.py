"""Endpoint workflow, job, agent, dan event (SSE)."""

from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import auth_enabled, get_engine, get_worker, token_subject
from app.core.db import get_db
from app.core.events import bus
from app.models.orm import AgentLog, AgentRun, Job, JobStatus, WorkflowRun, utcnow
from app.schemas.api import AgentLogOut, AgentRunOut, JobOut, WorkflowApprove, WorkflowRunRequest
from app.services.agents import agent_catalog
from app.services.types import ProviderError
from app.services.workflow.stages import stage_keys

router = APIRouter(prefix="/api", tags=["workflow"])


def _job_out(job: Job) -> JobOut:
    return JobOut(
        id=job.id,
        project_id=job.project_id,
        kind=job.kind,
        stage_key=job.stage_key,
        payload=job.payload or {},
        status=job.status,
        priority=job.priority,
        resource=job.resource,
        attempts=job.attempts,
        max_attempts=job.max_attempts,
        progress=job.progress,
        message=job.message,
        error=job.error,
        result=job.result or {},
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )


def _workflow_out(run: WorkflowRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "project_id": run.project_id,
        "status": run.status,
        "from_stage": run.from_stage,
        "to_stage": run.to_stage,
        "review": run.review,
        "auto_fix": run.auto_fix,
        "options": run.options or {},
        "message": run.message,
        "created_at": run.created_at,
        "updated_at": run.updated_at,
    }


def _run_out(run: AgentRun) -> AgentRunOut:
    return AgentRunOut(
        id=run.id,
        project_id=run.project_id,
        stage_key=run.stage_key,
        agent_key=run.agent_key,
        agent_name=run.agent_name,
        status=run.status,
        input=run.input or {},
        output=run.output or {},
        error=run.error,
        attempt=run.attempt,
        job_id=run.job_id,
        started_at=run.started_at,
        finished_at=run.finished_at,
        created_at=run.created_at,
    )


def _validate_stages(body: WorkflowRunRequest) -> None:
    valid = set(stage_keys())
    for stage in (body.from_stage, body.to_stage):
        if stage is not None and stage not in valid:
            raise HTTPException(400, f"Tahap '{stage}' tidak dikenal.")


# --- workflow -----------------------------------------------------------------


@router.post("/projects/{project_id}/workflow/start")
def start_workflow(
    project_id: str,
    body: WorkflowRunRequest,
    db: Session = Depends(get_db),
    engine: Any = Depends(get_engine),
    worker: Any = Depends(get_worker),
) -> dict[str, Any]:
    _validate_stages(body)
    try:
        workflow, job = engine.start_workflow(
            db,
            project_id,
            from_stage=body.from_stage,
            to_stage=body.to_stage,
            review=body.review,
            auto_fix=body.auto_fix,
            force=body.force,
        )
    except ProviderError as exc:
        raise HTTPException(404, str(exc)) from exc
    worker.notify()
    return {"workflow": _workflow_out(workflow), "job": _job_out(job)}


@router.post("/projects/{project_id}/workflow/continue")
def continue_workflow(
    project_id: str,
    body: WorkflowApprove | None = None,
    db: Session = Depends(get_db),
    engine: Any = Depends(get_engine),
    worker: Any = Depends(get_worker),
) -> dict[str, Any]:
    try:
        workflow, job = engine.continue_workflow(db, project_id)
    except ProviderError as exc:
        raise HTTPException(404, str(exc)) from exc
    worker.notify()
    return {"workflow": _workflow_out(workflow), "job": _job_out(job)}


@router.post("/projects/{project_id}/workflow/cancel")
def cancel_workflow(
    project_id: str, db: Session = Depends(get_db), engine: Any = Depends(get_engine)
) -> dict[str, Any]:
    return engine.cancel(db, project_id)


@router.get("/projects/{project_id}/workflow")
def get_workflow(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    runs = (
        db.query(WorkflowRun)
        .filter(WorkflowRun.project_id == project_id)
        .order_by(WorkflowRun.created_at.desc())
        .limit(10)
        .all()
    )
    jobs = (
        db.query(Job)
        .filter(Job.project_id == project_id)
        .order_by(Job.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "workflow": _workflow_out(runs[0]) if runs else None,
        "history": [_workflow_out(run) for run in runs],
        "jobs": [_job_out(job) for job in jobs],
    }


# --- job ----------------------------------------------------------------------


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(
    project_id: str | None = None,
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[JobOut]:
    query = db.query(Job)
    if project_id:
        query = query.filter(Job.project_id == project_id)
    if status:
        query = query.filter(Job.status == status)
    jobs = query.order_by(Job.created_at.desc()).limit(limit).all()
    return [_job_out(job) for job in jobs]


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)) -> JobOut:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job tidak ditemukan.")
    return _job_out(job)


@router.post("/jobs/{job_id}/cancel", response_model=JobOut)
def cancel_job(job_id: str, db: Session = Depends(get_db), engine: Any = Depends(get_engine)) -> JobOut:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job tidak ditemukan.")
    if job.status == JobStatus.PENDING:
        job.status = JobStatus.CANCELLED
        job.finished_at = utcnow()
        db.commit()
    elif job.status == JobStatus.RUNNING and job.project_id:
        engine.cancel(db, job.project_id)
        db.refresh(job)
    return _job_out(job)


# --- agent --------------------------------------------------------------------


@router.get("/agents")
def list_agents() -> dict[str, Any]:
    return {"agents": agent_catalog()}


@router.get("/projects/{project_id}/agent-runs", response_model=list[AgentRunOut])
def list_agent_runs(
    project_id: str,
    stage: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[AgentRunOut]:
    query = db.query(AgentRun).filter(AgentRun.project_id == project_id)
    if stage:
        query = query.filter(AgentRun.stage_key == stage)
    runs = query.order_by(AgentRun.created_at.desc()).limit(limit).all()
    return [_run_out(run) for run in runs]


@router.get("/agent-runs/{run_id}/logs", response_model=list[AgentLogOut])
def list_agent_logs(run_id: str, db: Session = Depends(get_db)) -> list[AgentLogOut]:
    if db.get(AgentRun, run_id) is None:
        raise HTTPException(404, "Agent run tidak ditemukan.")
    logs = db.query(AgentLog).filter(AgentLog.agent_run_id == run_id).order_by(AgentLog.id).all()
    return [
        AgentLogOut(id=log.id, agent_run_id=log.agent_run_id, level=log.level, message=log.message,
                    created_at=log.created_at)
        for log in logs
    ]


# --- event (SSE) --------------------------------------------------------------


@router.get("/events")
async def events(
    request: Request,
    project_id: str | None = None,
    token: str | None = None,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Aliran event real-time. ``Last-Event-ID`` dipakai untuk menyusul setelah tersambung ulang."""
    if auth_enabled(request, db) and token_subject(token) is None:
        raise HTTPException(401, "Login diperlukan.")
    last_id = request.headers.get("Last-Event-ID")
    try:
        last = int(last_id) if last_id else None
    except ValueError:
        last = None

    async def stream() -> AsyncIterator[str]:
        iterator = bus.subscribe(last).__aiter__()
        while True:
            if await request.is_disconnected():
                break
            try:
                event = await asyncio.wait_for(iterator.__anext__(), timeout=15.0)
            except asyncio.TimeoutError:
                yield ": ping\n\n"
                continue
            except StopAsyncIteration:  # pragma: no cover
                break
            if project_id and event.project_id not in (None, project_id):
                continue
            yield event.to_sse()

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
