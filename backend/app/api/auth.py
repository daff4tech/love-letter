"""Autentikasi opsional: satu akun lokal + JWT. Default tanpa login."""

from __future__ import annotations

import hmac
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps import auth_enabled, bearer, require_auth, token_subject
from app.core.db import get_db
from app.core.security import create_token, hash_password, verify_password
from app.models.orm import User
from app.schemas.api import LoginRequest, PasswordSetup

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token_response(request: Request, subject: str) -> dict[str, Any]:
    ttl = request.app.state.ctx.settings.jwt_ttl_hours
    return {"token": create_token(subject), "token_type": "bearer", "expires_in": ttl * 3600}


@router.get("/status")
def auth_status(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    enabled = auth_enabled(request, db)
    authenticated = not enabled or token_subject(credentials.credentials if credentials else None) is not None
    return {"enabled": enabled, "authenticated": authenticated}


@router.post("/login")
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    settings = request.app.state.ctx.settings
    if settings.auth_password:
        if not hmac.compare_digest(body.password, settings.auth_password):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Username atau password salah.")
        subject = body.username
    else:
        user = db.query(User).filter(User.username == body.username).first()
        if user is None or not verify_password(body.password, user.password_hash):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Username atau password salah.")
        subject = user.username
    return _token_response(request, subject)


@router.post("/setup", status_code=201)
def setup(body: PasswordSetup, request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Buat satu akun lokal; setelah ini semua endpoint API memerlukan login."""
    if auth_enabled(request, db):
        raise HTTPException(status.HTTP_409_CONFLICT, "Autentikasi sudah diaktifkan.")
    user = User(username=body.username, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return _token_response(request, user.username)


@router.post("/disable")
def disable(db: Session = Depends(get_db), _subject: str | None = Depends(require_auth)) -> dict[str, Any]:
    db.query(User).delete()
    db.commit()
    return {"enabled": False}
