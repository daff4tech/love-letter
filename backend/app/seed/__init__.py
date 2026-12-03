"""Pengisian awal tabel provider dari katalog."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.orm import Provider
from app.seed.catalog import PROVIDERS

_FIELDS = (
    "name", "categories", "base_url", "auth_style", "enabled", "requires_key", "tested",
    "docs_url", "key_url", "free_tier_note", "notes", "sort_order",
)


def seed_providers(db: Session) -> int:
    """Sisipkan/perbarui baris provider. Mengembalikan jumlah provider yang disentuh."""
    touched = 0
    for item in PROVIDERS:
        row = db.get(Provider, item["key"])
        if row is None:
            row = Provider(key=item["key"])
            db.add(row)
        for field in _FIELDS:
            if field in item:
                setattr(row, field, item[field])
        touched += 1
    db.commit()
    return touched
