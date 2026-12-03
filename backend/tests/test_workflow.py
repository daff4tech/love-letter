"""Uji end-to-end workflow: 13 tahap dengan adapter LLM/TTS/STT palsu dan render nyata."""

from __future__ import annotations

from typing import Any

import pytest

from tests.conftest import wait_for_job

FINAL_STATES = {"Completed", "Failed", "Waiting for User", "Cancelled"}


@pytest.fixture(scope="module")
def pipeline(client, fake_models) -> dict[str, Any]:
    client.put("/api/settings", json={"values": {"resolution": "320x240", "fps": 12, "tts_lang": "id"}})
    project = client.post(
        "/api/projects",
        json={
            "name": "Jalan Pulang",
            "idea": "Seekor kucing kecil mencari jalan pulang di kota yang hujan.",
            "settings": {"scene_count": 2},
        },
    ).json()
    started = client.post(f"/api/projects/{project['id']}/workflow/start", json={"review": False}).json()
    job = wait_for_job(client, started["job"]["id"], timeout=240)
    detail = client.get(f"/api/projects/{project['id']}").json()
    return {"project": project, "job": job, "detail": detail, "workflow": started["workflow"]}


def test_workflow_completed(pipeline):
    job = pipeline["job"]
    assert job["status"] == "Completed", job.get("error") or job.get("message")
    assert job["result"]["status"] == "done"
    assert job["result"]["stages"][0] == "research"
    assert job["result"]["stages"][-1] == "final"


def test_all_stages_completed(pipeline):
    stages = {stage["key"]: stage for stage in pipeline["detail"]["stages"]}
    assert all(stage["status"] == "completed" for stage in stages.values()), {
        key: stage["status"] for key, stage in stages.items() if stage["status"] != "completed"
    }
    assert stages["research"]["data"]["logline"].startswith("Seekor kucing")
    assert stages["script"]["data"]["title"] == "Jalan Pulang"
    assert len(stages["script"]["data"]["scenes"]) == 2
    assert stages["storyboard"]["data"]["scenes"][0]["music_mood"] == "calm"
    assert stages["characters"]["data"]["characters"][0]["name"] == "Ayu"
    assert stages["images"]["data"]["adapter"] == "procedural"
    assert stages["animation"]["data"]["adapter"] == "kenburns"
    assert stages["voice"]["data"]["adapter"] == "supertonic"
    assert len(stages["voice"]["data"]["lines"]) == 4
    assert stages["qc"]["data"]["passed"] is True
    assert stages["final"]["data"]["qc_passed"] is True


def test_scenes_and_assets(pipeline):
    detail = pipeline["detail"]
    scenes = detail["scenes"]
    assert [scene["spec"]["title"] for scene in scenes] == ["Hujan turun", "Rumah"]
    assert scenes[0]["spec"]["duration_sec"] == 2.0
    assert scenes[0]["spec"]["image_prompt"].startswith("Hujan turun")
    assert scenes[0]["spec"]["camera"]["direction"] == "in"
    assert scenes[1]["spec"]["dialogue"][0]["character"] == "Ayu"
    for scene in scenes:
        assert {"image", "clip", "voice", "music"} <= set(scene["assets"])
        assert len(scene["assets"]["voice"]) == 2
        assert scene["assets"]["image"][0]["meta"]["ai"] is False  # kartu prosedural
        assert scene["assets"]["clip"][0]["meta"]["ai"] is False  # Ken Burns

    kinds = {asset["kind"] for asset in detail["assets"]}
    assert {"reference", "image", "clip", "voice", "sfx", "music", "edit", "final"} <= kinds
    final = next(asset for asset in detail["assets"] if asset["kind"] == "final")
    assert final["url"].startswith("/media/projects/")
    assert final["size_bytes"] > 1000
    assert pipeline["project"]["id"] in final["url"]


def test_final_video_is_playable(client, pipeline):
    final = next(asset for asset in pipeline["detail"]["assets"] if asset["kind"] == "final")
    response = client.get(final["url"])
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("video/mp4")
    assert len(response.content) == final["size_bytes"]


def test_agent_runs_and_logs(client, pipeline):
    pid = pipeline["project"]["id"]
    runs = client.get(f"/api/projects/{pid}/agent-runs").json()
    assert len(runs) == 11  # 10 agent + finalizer
    assert all(run["status"] == "Completed" for run in runs)
    assert {run["agent_key"] for run in runs} == {
        "story_researcher", "script_writer", "storyboard_director", "character_designer", "image_generator",
        "animation_director", "voice_director", "sound_designer", "video_editor", "quality_control", "finalizer",
    }
    logs = client.get(f"/api/agent-runs/{runs[0]['id']}/logs").json()
    assert logs and all(log["message"] for log in logs)


def test_regenerate_scene_reruns_edit(client, pipeline):
    pid = pipeline["project"]["id"]
    scene = pipeline["detail"]["scenes"][0]
    before_image = scene["assets"]["image"][0]
    before_edit = next(asset for asset in pipeline["detail"]["assets"] if asset["kind"] == "edit")

    response = client.post(
        f"/api/projects/{pid}/scenes/{scene['id']}/regenerate",
        json={"stage": "images", "prompt": "kucing kecil di bawah lampu jalan", "seed": 42},
    )
    assert response.status_code == 200
    job = wait_for_job(client, response.json()["job_id"], timeout=240)
    assert job["status"] == "Completed", job.get("error")
    assert job["result"]["chained"] == ["animation", "edit", "qc"]

    detail = client.get(f"/api/projects/{pid}").json()
    new_scene = detail["scenes"][0]
    assert new_scene["assets"]["image"][0]["id"] != before_image["id"]
    assert new_scene["assets"]["image"][0]["meta"]["prompt"] == "kucing kecil di bawah lampu jalan"
    assert new_scene["assets"]["clip"][0]["id"] != scene["assets"]["clip"][0]["id"]
    new_edit = next(asset for asset in detail["assets"] if asset["kind"] == "edit")
    assert new_edit["id"] != before_edit["id"]
    stages = {stage["key"]: stage for stage in detail["stages"]}
    assert stages["qc"]["data"]["passed"] is True


def test_review_mode_pauses_after_each_stage(client, fake_models):
    project = client.post("/api/projects", json={"name": "Review", "idea": "Kucing kecil dan hujan."}).json()
    started = client.post(
        f"/api/projects/{project['id']}/workflow/start",
        json={"from_stage": "research", "to_stage": "script", "review": True},
    ).json()
    job = wait_for_job(client, started["job"]["id"], timeout=120)
    assert job["status"] == "Waiting for User"
    assert "persetujuan" in job["message"]
    stages = {stage["key"]: stage for stage in client.get(f"/api/projects/{project['id']}/stages").json()}
    assert stages["research"]["status"] == "completed"
    assert stages["research"]["needs_approval"] is True
    assert stages["script"]["status"] == "pending"

    resumed = client.post(f"/api/projects/{project['id']}/workflow/continue").json()
    job = wait_for_job(client, resumed["job"]["id"], timeout=120)
    assert job["status"] == "Waiting for User"
    stages = {stage["key"]: stage for stage in client.get(f"/api/projects/{project['id']}/stages").json()}
    assert stages["script"]["status"] == "completed"


def test_cancel_while_waiting_for_review(client, fake_models):
    project = client.post("/api/projects", json={"name": "Batal", "idea": "Kucing kecil dan hujan."}).json()
    started = client.post(
        f"/api/projects/{project['id']}/workflow/start",
        json={"from_stage": "research", "to_stage": "script", "review": True},
    ).json()
    job = wait_for_job(client, started["job"]["id"], timeout=120)
    assert job["status"] == "Waiting for User"

    cancelled = client.post(f"/api/projects/{project['id']}/workflow/cancel").json()
    assert cancelled["jobs"] == 1
    assert cancelled["workflows"] == 1
    assert client.get(f"/api/jobs/{job['id']}").json()["status"] == "Cancelled"
    assert client.get(f"/api/projects/{project['id']}/workflow").json()["workflow"]["status"] == "cancelled"
    # Workflow yang sudah dibatalkan tidak bisa dilanjutkan.
    assert client.post(f"/api/projects/{project['id']}/workflow/continue").status_code == 404


def test_cancel_during_stage_wins_over_review_pause(client, fake_models, monkeypatch):
    """Pembatalan yang masuk saat tahap berjalan tidak boleh dikalahkan oleh jeda review."""
    from app.core.db import new_session
    from app.main import app

    engine = app.state.engine
    project = client.post("/api/projects", json={"name": "Balapan", "idea": "Kucing kecil dan hujan."}).json()
    original = engine._run_stage

    async def cancelling(db, project_row, key, options, **kwargs):
        outcome = await original(db, project_row, key, options, **kwargs)
        other = new_session()
        try:
            engine.cancel(other, project_row.id)
        finally:
            other.close()
        return outcome

    monkeypatch.setattr(engine, "_run_stage", cancelling)
    started = client.post(
        f"/api/projects/{project['id']}/workflow/start",
        json={"from_stage": "research", "to_stage": "script", "review": True},
    ).json()
    job = wait_for_job(client, started["job"]["id"], timeout=120)
    assert job["status"] == "Cancelled"
    workflow = client.get(f"/api/projects/{project['id']}/workflow").json()["workflow"]
    assert workflow["status"] == "cancelled"


def test_workflow_without_idea_waits_for_user(client):
    project = client.post("/api/projects", json={"name": "Tanpa Ide"}).json()
    started = client.post(f"/api/projects/{project['id']}/workflow/start", json={}).json()
    job = wait_for_job(client, started["job"]["id"], timeout=60)
    assert job["status"] == "Waiting for User"
    assert "ide" in job["message"].lower()

    client.patch(f"/api/projects/{project['id']}", json={"idea": "Kucing kecil mencari rumah."})
    resumed = client.post(f"/api/projects/{project['id']}/workflow/continue").json()
    job = wait_for_job(client, resumed["job"]["id"], timeout=120)
    assert job["status"] in FINAL_STATES
    stages = {stage["key"]: stage for stage in client.get(f"/api/projects/{project['id']}/stages").json()}
    assert stages["research"]["status"] == "completed"


def test_invalid_stage_rejected(client):
    project = client.post("/api/projects", json={"name": "Validasi", "idea": "Ide."}).json()
    response = client.post(
        f"/api/projects/{project['id']}/workflow/start", json={"from_stage": "tidak-ada"}
    )
    assert response.status_code == 400
    assert client.post(f"/api/projects/{project['id']}/stages/tidak-ada/run").status_code == 400
    assert client.post("/api/projects/prj_tidak-ada/workflow/start", json={}).status_code == 404
