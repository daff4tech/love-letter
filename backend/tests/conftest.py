"""Fixture bersama: direktori data sementara, aplikasi uji, dan adapter palsu."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

# Lingkungan harus siap sebelum ``app.core.config.get_settings`` dipanggil pertama kali.
_DATA_DIR = Path(tempfile.mkdtemp(prefix="d4ai-tests-"))
os.environ["D4AI_DATA_DIR"] = str(_DATA_DIR)
os.environ["D4AI_LLM_AUTO_START"] = "false"
os.environ["D4AI_WORKER_CONCURRENCY"] = "1"
os.environ["D4AI_AUTH_PASSWORD"] = ""
# Tes tidak boleh bergantung pada apakah frontend/dist sudah dibangun.
os.environ["D4AI_SERVE_FRONTEND"] = "false"


@pytest.fixture(scope="session")
def data_dir() -> Path:
    return _DATA_DIR


@pytest.fixture(scope="session")
def client(data_dir: Path):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def fake_models():
    """Ganti LLM, TTS, dan STT lokal dengan adapter palsu yang deterministik."""
    import numpy as np

    from app.core.db import new_session
    from app.models.orm import Asset
    from app.services.llm.llama_cpp import LlamaCppProvider
    from app.services.stt.whisper import WhisperProvider
    from app.services.tts.supertonic import SupertonicProvider
    from app.services.types import AudioResult, LLMResult, STTResult

    def field(text: str, label: str) -> str:
        match = re.search(rf"{re.escape(label)}\s*(.+)", text)
        return match.group(1).strip() if match else ""

    def canned(system: str, user: str) -> dict[str, Any]:
        if "story researcher" in system:
            return {
                "concept": "Kucing kecil mencari jalan pulang di tengah hujan.",
                "logline": "Seekor kucing kecil menembus hujan untuk pulang.",
                "genre": "drama",
                "audience": "semua umur",
                "appeal": ["menggemaskan", "emosional"],
                "tone": "hangat",
                "themes": ["pulang", "harapan"],
                "visual_style": "ilustrasi sinematik",
                "risks": ["durasi singkat"],
            }
        if "script writer" in system:
            return {
                "title": "Jalan Pulang",
                "logline": "Seekor kucing kecil menembus hujan untuk pulang.",
                "scenes": [
                    {
                        "title": "Hujan turun",
                        "narration": "Hujan turun di kota. Kucing kecil itu berjalan sendirian.",
                        "dialogue": [],
                    },
                    {
                        "title": "Rumah",
                        "narration": "Akhirnya ia sampai di depan pintu yang hangat.",
                        "dialogue": [{"character": "Ayu", "line": "Kamu pulang."}],
                    },
                ],
            }
        if "storyboard director" in system:
            title = field(user, "Scene title:") or "Scene"
            return {
                "title": title,
                "visual": f"{title}: kucing kecil di jalan basah.",
                "shot": {
                    "composition": "wide",
                    "angle": "eye level",
                    "movement": "zoom in",
                    "mood": "hangat",
                    "lighting": "malam, lampu jalan",
                },
                "duration_sec": 2.0,
                "sfx": ["rain"],
                "ambience": "city",
                "music_mood": "calm",
            }
        if "character designer" in system:
            return {
                "characters": [
                    {
                        "name": "Ayu",
                        "role": "protagonis",
                        "description": "Anak perempuan pemilik kucing.",
                        "visual_traits": ["rambut pendek", "jaket kuning"],
                        "colors": ["kuning", "biru"],
                        "consistency_tokens": ["jaket kuning", "rambut pendek"],
                        "voice_speaker": 1,
                        "voice_speed": 1.0,
                    }
                ]
            }
        if "image prompt engineer" in system:
            title = field(user, "Scene:") or "Scene"
            return {
                "title": title,
                "prompt": f"{title}, a small cat on a rainy street, cinematic illustration",
                "negative_prompt": "blurry, watermark",
            }
        if "animation director" in system:
            title = field(user, "Scene:") or "Scene"
            return {"title": title, "animation_prompt": "slow zoom in", "direction": "in", "strength": 0.1}
        return {}

    async def fake_generate(self, messages, *, temperature=0.7, max_tokens=1024, model=None, json_mode=False):
        payload = canned(messages[0]["content"], messages[-1]["content"])
        return LLMResult(
            text=json.dumps(payload, ensure_ascii=False), provider="fake", model="fake-llm", latency_ms=1.0
        )

    async def fake_synthesize(self, text, *, speaker=0, speed=1.0, lang="id", seed=None):
        sample_rate = 22050
        count = int(sample_rate * max(0.6, min(3.0, len(text) / 14.0)))
        t = np.arange(count) / sample_rate
        samples = (0.25 * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)
        return AudioResult(samples=samples, sample_rate=sample_rate, provider="fake", model="fake-tts")

    async def fake_transcribe(self, audio, *, lang=None, word_timestamps=True, sample_rate=16000):
        db = new_session()
        try:
            asset = db.query(Asset).filter(Asset.path.like(f"%{Path(str(audio)).name}")).first()
            text = str((asset.meta or {}).get("text", "")) if asset else ""
        finally:
            db.close()
        return STTResult(text=text, language=lang or "id", duration=1.0, provider="fake", model="fake-stt")

    originals = (
        LlamaCppProvider.generate,
        SupertonicProvider.synthesize,
        WhisperProvider.transcribe,
    )
    LlamaCppProvider.generate = fake_generate
    SupertonicProvider.synthesize = fake_synthesize
    WhisperProvider.transcribe = fake_transcribe
    try:
        yield
    finally:
        LlamaCppProvider.generate, SupertonicProvider.synthesize, WhisperProvider.transcribe = originals


def wait_for_job(client, job_id: str, timeout: float = 180.0) -> dict[str, Any]:
    """Tunggu sampai job selesai (Completed/Failed/Waiting for User/Cancelled)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in {"Completed", "Failed", "Waiting for User", "Cancelled"}:
            return job
        time.sleep(0.2)
    raise AssertionError(f"Job {job_id} tidak selesai dalam {timeout} dtk")
