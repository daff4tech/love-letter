"""Uji penyajian SPA dari frontend/dist."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def spa_client(tmp_path, monkeypatch):
    from app.core.config import get_settings
    from app.main import create_app

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>SPA</title>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (dist / "favicon.svg").write_text("<svg/>", encoding="utf-8")

    settings = get_settings()
    monkeypatch.setattr(settings, "frontend_dist", dist)
    monkeypatch.setattr(settings, "serve_frontend", True)
    # Tanpa ``with`` lifespan tidak dijalankan; rute SPA tidak butuh konteks aplikasi.
    return TestClient(create_app())


def test_spa_serves_index_for_routes(spa_client):
    index = spa_client.get("/")
    assert index.status_code == 200
    assert "<title>SPA</title>" in index.text
    assert spa_client.get("/p/prj_1/agents").text == index.text
    assert spa_client.get("/settings").text == index.text


def test_spa_serves_static_files(spa_client):
    script = spa_client.get("/assets/app.js")
    assert script.status_code == 200
    assert "console.log" in script.text
    assert spa_client.get("/favicon.svg").status_code == 200


def test_spa_does_not_answer_unknown_files_with_html(spa_client):
    assert spa_client.get("/d4ai.db").status_code == 404
    assert spa_client.get("/api/tidak-ada").status_code == 404
    assert spa_client.get("/media/d4ai.db").status_code == 404
    # Path traversal yang tidak dinormalisasi klien.
    assert spa_client.get("/%2e%2e/d4ai.db").status_code == 404
    assert spa_client.get("/assets/%2e%2e/%2e%2e/d4ai.db").status_code == 404
