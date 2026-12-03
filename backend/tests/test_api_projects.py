"""Uji proyek: CRUD, tahap, versi, scene, dan penandaan tahap yang perlu diulang."""

from __future__ import annotations

import pytest


@pytest.fixture()
def project(client):
    response = client.post(
        "/api/projects",
        json={"name": "Uji Proyek", "idea": "Seekor kucing kecil mencari jalan pulang."},
    )
    assert response.status_code == 201
    return response.json()


def test_create_project_initializes_stages(client, project):
    assert project["stage_summary"]["create_project"] == "completed"
    assert project["stage_summary"]["idea"] == "completed"
    assert project["stage_summary"]["research"] == "pending"
    assert len(project["stage_summary"]) == 13
    assert project["scene_count"] == 0
    assert project["has_final"] is False


def test_project_detail_and_update(client, project):
    detail = client.get(f"/api/projects/{project['id']}").json()
    assert len(detail["stages"]) == 13
    assert detail["stages"][0]["key"] == "create_project"
    assert detail["stages"][0]["data"]["name"] == "Uji Proyek"

    updated = client.patch(
        f"/api/projects/{project['id']}", json={"name": "Nama Baru", "idea": "Ide baru yang lebih panjang."}
    ).json()
    assert updated["name"] == "Nama Baru"
    assert updated["idea"] == "Ide baru yang lebih panjang."
    stages = client.get(f"/api/projects/{project['id']}/stages").json()
    by_key = {stage["key"]: stage for stage in stages}
    assert by_key["idea"]["status"] == "completed"
    assert by_key["idea"]["data"]["idea"] == "Ide baru yang lebih panjang."
    assert by_key["research"]["status"] == "pending"
    assert by_key["idea"]["version_no"] == 2


def test_stage_data_versions_and_restore(client, project):
    pid = project["id"]
    assert client.put(f"/api/projects/{pid}/stages/research/data", json={"data": {"logline": "v1"}}).status_code == 200
    assert client.put(f"/api/projects/{pid}/stages/research/data", json={"data": {"logline": "v2"}}).status_code == 200
    versions = client.get(f"/api/projects/{pid}/stages/research/versions").json()
    assert [version["version_no"] for version in versions] == [2, 1]
    assert versions[0]["data"]["logline"] == "v2"

    restored = client.post(f"/api/projects/{pid}/stages/research/versions/1/restore").json()
    assert restored["version_no"] == 3
    assert restored["data"]["logline"] == "v1"
    stages = {stage["key"]: stage for stage in client.get(f"/api/projects/{pid}/stages").json()}
    assert stages["script"]["status"] == "pending"
    assert client.post(f"/api/projects/{pid}/stages/research/versions/99/restore").status_code == 404
    assert client.get(f"/api/projects/{pid}/stages/tidak-ada").status_code == 404


def test_scene_crud_marks_downstream_stale(client, project):
    pid = project["id"]
    first = client.post(
        f"/api/projects/{pid}/scenes",
        json={"spec": {"title": "Scene 1", "narration": "Halo dunia.", "duration_sec": 3}},
    ).json()
    second = client.post(
        f"/api/projects/{pid}/scenes",
        json={"spec": {"title": "Scene 2", "narration": "Sampai jumpa.", "duration_sec": 3}},
    ).json()
    assert [first["order_index"], second["order_index"]] == [0, 1]

    # Tandai tahap gambar selesai secara manual, lalu ubah narasi → tahap suara dan seterusnya menjadi pending.
    client.put(f"/api/projects/{pid}/stages/images/data", json={"data": {"selesai": True}})
    client.put(f"/api/projects/{pid}/stages/voice/data", json={"data": {"selesai": True}})
    stages = {stage["key"]: stage for stage in client.get(f"/api/projects/{pid}/stages").json()}
    assert stages["images"]["status"] == "completed"
    assert stages["voice"]["status"] == "completed"

    patched = client.patch(
        f"/api/projects/{pid}/scenes/{first['id']}", json={"spec": {"title": "Scene 1", "narration": "Narasi baru."}}
    ).json()
    assert patched["revision"] == 2
    assert patched["spec"]["narration"] == "Narasi baru."
    assert patched["spec"]["duration_sec"] == 5.0  # default SceneSpec
    stages = {stage["key"]: stage for stage in client.get(f"/api/projects/{pid}/stages").json()}
    assert stages["images"]["status"] == "completed"  # narasi tidak memengaruhi gambar
    assert stages["voice"]["status"] == "pending"
    assert stages["edit"]["status"] == "pending"

    reordered = client.post(
        f"/api/projects/{pid}/scenes/reorder", json={"scene_ids": [second["id"], first["id"]]}
    ).json()
    assert [scene["id"] for scene in reordered] == [second["id"], first["id"]]
    assert [scene["order_index"] for scene in reordered] == [0, 1]

    assert client.delete(f"/api/projects/{pid}/scenes/{second['id']}").status_code == 200
    remaining = client.get(f"/api/projects/{pid}/scenes").json()
    assert [scene["id"] for scene in remaining] == [first["id"]]
    assert remaining[0]["order_index"] == 0
    assert client.patch(f"/api/projects/{pid}/scenes/{second['id']}", json={"spec": {}}).status_code == 404


def test_assets_listing_empty(client, project):
    assert client.get(f"/api/projects/{project['id']}/assets").json() == []
    assert client.get("/api/assets/tidak-ada").status_code == 404


def test_delete_project(client):
    created = client.post("/api/projects", json={"name": "Sementara"}).json()
    assert client.delete(f"/api/projects/{created['id']}").status_code == 200
    assert client.get(f"/api/projects/{created['id']}").status_code == 404
