"""Konteks aplikasi: dependensi bersama untuk adapter, agent, dan workflow engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.core.config import Settings, get_settings
from app.core.db import get_session_factory
from app.services.resources import ResourceManager
from app.services.secrets import SecretStore
from app.services.settings_service import SettingsService


@dataclass
class AppContext:
    settings: Settings
    session_factory: Any
    secrets: SecretStore
    app_settings: SettingsService
    resources: ResourceManager
    registry: Any = None
    engine: Any = None
    extras: dict[str, Any] = field(default_factory=dict)


def build_context(settings: Settings | None = None) -> AppContext:
    from app.services.registry import AdapterRegistry

    settings = settings or get_settings()
    factory = get_session_factory()
    ctx = AppContext(
        settings=settings,
        session_factory=factory,
        secrets=SecretStore(factory),
        app_settings=SettingsService(factory, settings),
        resources=ResourceManager(),
    )
    ctx.registry = AdapterRegistry(ctx)
    for name, capacity in (ctx.app_settings.get("resources") or {}).items():
        try:
            ctx.resources.set_capacity(name, int(capacity))
        except (TypeError, ValueError):  # pragma: no cover
            continue
    return ctx
