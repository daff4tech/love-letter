"""Uji autentikasi opsional: default tanpa login, satu akun lokal + JWT."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def auth_client(data_dir):
    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
        # Pastikan autentikasi kembali nonaktif untuk tes lain.
        test_client.post("/api/auth/disable", headers={"Authorization": "Bearer x"})


def test_auth_disabled_by_default(auth_client):
    assert auth_client.get("/api/auth/status").json() == {"enabled": False, "authenticated": True}
    assert auth_client.get("/api/projects").status_code == 200


def test_setup_login_and_disable(auth_client):
    assert auth_client.post("/api/auth/setup", json={"username": "admin", "password": "rahasia123"}).status_code == 201
    assert auth_client.get("/api/auth/status").json()["enabled"] is True
    assert auth_client.get("/api/projects").status_code == 401
    assert auth_client.get("/api/health").status_code == 200  # kesehatan tetap publik

    assert auth_client.post("/api/auth/login", json={"username": "admin", "password": "salah"}).status_code == 401
    token = auth_client.post("/api/auth/login", json={"username": "admin", "password": "rahasia123"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert auth_client.get("/api/projects", headers=headers).status_code == 200
    assert auth_client.get("/api/auth/status", headers=headers).json()["authenticated"] is True
    assert auth_client.get("/api/projects", headers={"Authorization": "Bearer tidak.valid"}).status_code == 401

    assert auth_client.post("/api/auth/setup", json={"username": "lain", "password": "rahasia123"}).status_code == 409
    assert auth_client.post("/api/auth/disable", headers=headers).status_code == 200
    assert auth_client.get("/api/projects").status_code == 200
