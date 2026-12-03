"""Koneksi database (SQLite + SQLAlchemy 2)."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _configure_sqlite(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _set_pragma(dbapi_connection, _record):  # pragma: no cover - dipanggil driver
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.close()


def init_engine(url: str | None = None) -> Engine:
    """Buat engine (idempoten). Dipanggil saat startup dan oleh fixture tes."""
    global _engine, _session_factory
    if _engine is not None and url is None:
        return _engine
    if _engine is not None:
        _engine.dispose()
    settings = get_settings()
    if url is None:
        settings.ensure_dirs()
        url = settings.db_url
    engine = create_engine(url, connect_args={"check_same_thread": False}, future=True)
    if url.startswith("sqlite"):
        _configure_sqlite(engine)
        if url.startswith("sqlite:////"):
            Path(url.replace("sqlite:////", "/")).parent.mkdir(parents=True, exist_ok=True)
    _engine = engine
    _session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    return engine


def get_engine() -> Engine:
    if _engine is None:
        return init_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    if _session_factory is None:
        init_engine()
    assert _session_factory is not None
    return _session_factory


def init_db() -> None:
    """Buat semua tabel bila belum ada."""
    from app import models  # noqa: F401  (mendaftarkan model ke metadata)

    Base.metadata.create_all(bind=get_engine())


def new_session() -> Session:
    return get_session_factory()()


def get_db() -> Generator[Session, None, None]:
    db = new_session()
    try:
        yield db
    finally:
        db.close()


def reset_engine() -> None:
    """Dipakai tes untuk menutup engine dan mengulang inisialisasi."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
