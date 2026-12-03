"""Uji endpoint kesehatan, katalog model, provider, dan pengaturan."""

from __future__ import annotations


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"]["ok"] is True
    assert body["ffmpeg"]["ok"] is True
    assert body["worker"]["running"] is True
    assert body["auth_enabled"] is False


def test_root_info(client):
    body = client.get("/").json()
    assert body["app"] == "D4-AI Studio"
    assert body["docs"] == "/docs"


def test_models_catalog(client):
    body = client.get("/api/models").json()
    assert len(body["models"]) == 31
    keys = {model["key"] for model in body["models"]}
    assert {"llama_cpp", "supertonic", "whisper", "procedural", "kenburns"} <= keys
    by_key = {model["key"]: model for model in body["models"]}
    assert by_key["procedural"]["status"] == "Tersedia"
    assert by_key["gemini"]["status"] == "Butuh API key"
    assert by_key["musetalk"]["status"] == "Belum tersedia"
    assert by_key["procedural"]["is_default"] is True
    assert by_key["procedural"]["ai"] is False


def test_model_health(client):
    body = client.get("/api/health/models/procedural").json()
    assert body["ok"] is True
    assert client.get("/api/health/models/tidak-ada").status_code == 404


def test_all_adapter_health_checks_run(client):
    """Tidak boleh ada adapter yang melempar exception saat pemeriksaan kesehatan."""
    models = client.get("/api/health/models").json()["models"]
    assert len(models) == 31
    broken = [item for item in models if item["detail"].startswith("Kesalahan:")]
    assert broken == [], broken
    for item in models:
        assert isinstance(item["ok"], bool)
        assert item["detail"]


def test_providers(client):
    providers = client.get("/api/providers").json()
    assert len(providers) == 11
    by_key = {provider["key"]: provider for provider in providers}
    assert by_key["gemini"]["configured"] is False
    assert by_key["ollama"]["requires_key"] is False
    # kunci API tidak pernah dikembalikan
    assert all("api_key" not in provider for provider in providers)


def test_provider_key_roundtrip(client):
    assert client.put("/api/providers/groq/key", json={"api_key": "gsk_test_secret_123"}).status_code == 200
    body = client.get("/api/providers").json()
    groq = next(provider for provider in body if provider["key"] == "groq")
    assert groq["configured"] is True
    assert groq["hint"] and "gsk_test_secret_123" not in groq["hint"]
    assert client.delete("/api/providers/groq/key").status_code == 200
    body = client.get("/api/providers").json()
    assert next(provider for provider in body if provider["key"] == "groq")["configured"] is False


def test_settings_validation(client):
    bad = client.put("/api/settings", json={"values": {"defaults": {"image": "kenburns"}}})
    assert bad.status_code == 400
    bad = client.put("/api/settings", json={"values": {"mode": "salah"}})
    assert bad.status_code == 400
    bad = client.put("/api/settings", json={"values": {"resolution": "besar"}})
    assert bad.status_code == 400
    ok = client.put("/api/settings", json={"values": {"resolution": "640x360", "fps": 24, "mode": "hybrid"}})
    assert ok.status_code == 200
    assert ok.json()["values"]["resolution"] == "640x360"
    assert ok.json()["values"]["mode"] == "hybrid"
    reset = client.post("/api/settings/reset").json()["values"]
    assert reset["resolution"] == "1280x720"
    assert reset["mode"] == "local"


def test_agents_catalog(client):
    agents = client.get("/api/agents").json()["agents"]
    assert len(agents) == 13
    with_agent = [row for row in agents if row["agent"]]
    assert len(with_agent) == 10
    assert {row["agent"] for row in with_agent} == {
        "story_researcher", "script_writer", "storyboard_director", "character_designer", "image_generator",
        "animation_director", "voice_director", "sound_designer", "video_editor", "quality_control",
    }


def test_media_directory_not_exposed(client):
    # Database dan log tidak boleh bisa diunduh lewat /media.
    assert client.get("/media/projects/../../d4ai.db").status_code == 404
    assert client.get("/media/d4ai.db").status_code == 404
