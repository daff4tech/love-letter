"""Dependensi FastAPI: konteks aplikasi, sesi DB, dan autentikasi opsional."""

from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import decode_token
from app.models.orm import User

bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}


def get_ctx(request: Request) -> Any:
    return request.app.state.ctx


def get_engine(request: Request) -> Any:
    return request.app.state.engine


def get_worker(request: Request) -> Any:
    return request.app.state.worker


def auth_enabled(request: Request, db: Session) -> bool:
    """Autentikasi aktif bila password diatur lewat environment atau ada akun lokal."""
    if request.app.state.ctx.settings.auth_password:
        return True
    return db.query(User.id).first() is not None


def token_subject(token: str | None) -> str | None:
    if not token:
        return None
    try:
        payload = decode_token(token)
    except Exception:
        return None
    return str(payload.get("sub") or "")


def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> str | None:
    if not auth_enabled(request, db):
        return None
    subject = token_subject(credentials.credentials if credentials else None)
    if subject is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Login diperlukan.", headers=_UNAUTHORIZED
        )
    return subject
