"""Penyimpanan secret provider (API key) — hanya di backend, terenkripsi."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.security import decrypt, encrypt, mask
from app.models.orm import Provider, ProviderSecret


class SecretStore:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def get(self, provider_key: str, db: Session | None = None) -> str | None:
        session = db or self._session_factory()
        try:
            row = session.get(ProviderSecret, provider_key)
            if row is None:
                return None
            return decrypt(row.ciphertext)
        finally:
            if db is None:
                session.close()

    def has(self, provider_key: str, db: Session | None = None) -> bool:
        session = db or self._session_factory()
        try:
            return session.get(ProviderSecret, provider_key) is not None
        finally:
            if db is None:
                session.close()

    def hint(self, provider_key: str, db: Session | None = None) -> str:
        session = db or self._session_factory()
        try:
            row = session.get(ProviderSecret, provider_key)
            return row.hint if row else ""
        finally:
            if db is None:
                session.close()

    def set(self, provider_key: str, api_key: str, db: Session | None = None) -> None:
        session = db or self._session_factory()
        try:
            row = session.get(ProviderSecret, provider_key)
            ciphertext = encrypt(api_key)
            if row is None:
                session.add(ProviderSecret(provider_key=provider_key, ciphertext=ciphertext, hint=mask(api_key)))
            else:
                row.ciphertext = ciphertext
                row.hint = mask(api_key)
            session.commit()
        finally:
            if db is None:
                session.close()

    def delete(self, provider_key: str, db: Session | None = None) -> bool:
        session = db or self._session_factory()
        try:
            row = session.get(ProviderSecret, provider_key)
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True
        finally:
            if db is None:
                session.close()

    def configured_map(self, db: Session | None = None) -> dict[str, str]:
        """provider_key → hint (tanpa pernah mengembalikan key)."""
        session = db or self._session_factory()
        try:
            return {row.provider_key: row.hint for row in session.query(ProviderSecret).all()}
        finally:
            if db is None:
                session.close()


def provider_base_url(db: Session, provider_key: str, default: str = "") -> str:
    provider = db.get(Provider, provider_key)
    return provider.base_url if provider and provider.base_url else default
