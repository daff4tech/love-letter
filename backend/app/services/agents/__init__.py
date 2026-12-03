"""Registry agent: 10 agent produksi yang masing-masing owning satu tahap."""

from __future__ import annotations

from typing import Any

from app.services.agents.base import Agent, AgentRunContext
from app.services.agents.edit_agents import Finalizer, QualityControl, VideoEditor
from app.services.agents.media_agents import AnimationDirector, ImageGenerator, SoundDesigner, VoiceDirector
from app.services.agents.text_agents import (
    CharacterDesigner,
    ScriptWriter,
    StoryboardDirector,
    StoryResearcher,
)
from app.services.workflow.stages import STAGES

AGENTS: dict[str, Agent] = {
    agent.key: agent
    for agent in (
        StoryResearcher(),
        ScriptWriter(),
        StoryboardDirector(),
        CharacterDesigner(),
        ImageGenerator(),
        AnimationDirector(),
        VoiceDirector(),
        SoundDesigner(),
        VideoEditor(),
        QualityControl(),
    )
}

FINALIZER = Finalizer()

# Tahap yang bisa diregenerasi per scene.
SCENE_STAGES = {"images", "animation", "voice", "audio"}


def agent_for_stage(stage_key: str) -> Any:
    """Agent (atau Finalizer) yang menjalankan sebuah tahap."""
    if stage_key == "final":
        return FINALIZER
    for definition in STAGES:
        if definition.key == stage_key and definition.agent:
            return AGENTS[definition.agent]
    raise KeyError(f"Tahap '{stage_key}' tidak memiliki agent.")


def agent_catalog() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for definition in STAGES:
        agent = AGENTS.get(definition.agent) if definition.agent else None
        rows.append(
            {
                "stage": definition.key,
                "stage_name": definition.name,
                "order": definition.order,
                "agent": definition.agent,
                "agent_name": agent.name if agent else "",
                "role": agent.role if agent else "",
                "description": agent.description if agent else definition.description,
                "scene_regenerate": definition.key in SCENE_STAGES,
            }
        )
    return rows


__all__ = [
    "AGENTS",
    "FINALIZER",
    "SCENE_STAGES",
    "Agent",
    "AgentRunContext",
    "agent_catalog",
    "agent_for_stage",
]
