"""Keamanan: enkripsi secret (Fernet), hash password, JWT."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from cryptography.fernet import Fernet, InvalidToken

from .config import Settings, get_settings

_MASTER_KEY_FILE = ".master_key"


class SecretError(RuntimeError):
    pass


def load_master_key(settings: Settings | None = None) -> bytes:
    """Master key Fernet.

    Urutan: env ``D4AI_MASTER_KEY`` → berkas ``<data_dir>/.master_key`` (dibuat
    otomatis dengan izin 0600 bila belum ada).
    """
    settings = settings or get_settings()
    if settings.master_key:
        return settings.master_key.encode()
    settings.ensure_dirs()
    path: Path = settings.data_dir / _MASTER_KEY_FILE
    if path.exists():
        return path.read_text().strip().encode()
    key = Fernet.generate_key()
    path.write_text(key.decode())
    try:
        os.chmod(path, 0o600)
    except OSError:  # pragma: no cover - filesystem tanpa dukungan chmod
        pass
    return key


def _fernet(settings: Settings | None = None) -> Fernet:
    return Fernet(load_master_key(settings))


def encrypt(plain: str, settings: Settings | None = None) -> str:
    return _fernet(settings).encrypt(plain.encode()).decode()


def decrypt(token: str, settings: Settings | None = None) -> str:
    try:
        return _fernet(settings).decrypt(token.encode()).decode()
    except (InvalidToken, ValueError) as exc:  # pragma: no cover
        raise SecretError("Secret tidak dapat didekripsi (master key berubah?)") from exc


def mask(secret: str) -> str:
    """Petunjuk aman: hanya 4 karakter terakhir."""
    if not secret:
        return ""
    tail = secret[-4:] if len(secret) > 4 else ""
    return f"••••{tail}"


# --- Password ---------------------------------------------------------------

_PBKDF2_ITERATIONS = 200_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iterations, salt_hex, digest_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


# --- JWT --------------------------------------------------------------------


def _jwt_secret(settings: Settings | None = None) -> bytes:
    settings = settings or get_settings()
    return hashlib.sha256(b"d4ai-jwt:" + load_master_key(settings)).digest()


def create_token(subject: str, settings: Settings | None = None, ttl_hours: int | None = None) -> str:
    settings = settings or get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=ttl_hours or settings.jwt_ttl_hours)).timestamp()),
    }
    return jwt.encode(payload, _jwt_secret(settings), algorithm="HS256")


def decode_token(token: str, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    return jwt.decode(token, _jwt_secret(settings), algorithms=["HS256"])


def random_id(prefix: str, length: int = 12) -> str:
    raw = base64.urlsafe_b64encode(secrets.token_bytes(length)).decode().rstrip("=")
    return f"{prefix}_{raw[:length]}"
