"""Agent teks: Story Researcher, Script Writer, Storyboard Director, Character Designer."""

from __future__ import annotations

import asyncio
import re
import uuid
from pathlib import Path
from typing import Any

from app.core.storage import storage
from app.models.orm import Character, Scene
from app.schemas.stage_data import (
    CharacterData,
    CharacterSheet,
    DialogueLine,
    ResearchData,
    SceneSpec,
    ScriptData,
    StoryboardData,
    StoryboardScene,
)
from app.services.agents.base import Agent, AgentRunContext
from app.services.project_service import (
    add_asset,
    apply_scene_spec,
    project_characters,
    scene_spec,
)
from app.services.types import ProviderError


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (text or "item").lower()).strip("_")[:40] or "item"


def _unique_path(project_id: str, kind: str, stem: str, suffix: str) -> Path:
    return storage.allocate(project_id, kind, f"{stem}_{uuid.uuid4().hex[:8]}{suffix}")


class StoryResearcher(Agent):
    key = "story_researcher"
    name = "Story Researcher"
    role = "Riset ide, konsep, genre, dan daya tarik"
    description = "Mengubah ide singkat menjadi konsep cerita: logline, genre, audiens, tema, daya tarik, dan risiko."

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        idea = arc.data("idea") or {"idea": arc.project.idea}
        llm = (await arc.provider("llm"))[1]
        arc.log("Menganalisis ide dan menyusun konsep cerita.")
        system = (
            "You are a story researcher for short animated films. Turn a raw idea into a clear, "
            f"filmable concept. Write every text value in {arc.language_name()}."
        )
        user = (
            f"Idea: {idea.get('idea') or arc.project.idea}\n"
            f"Genre: {idea.get('genre') or '-'}\n"
            f"Audience: {idea.get('audience') or '-'}\n"
            f"Notes: {idea.get('notes') or '-'}\n"
            "Produce: concept (2-3 sentences), logline (one sentence), genre, audience, "
            "appeal (3 short points), tone, themes (2-4 words), visual_style, risks (1-2 points)."
        )
        data, result = await llm.generate_structured(system=system, user=user, schema=ResearchData, max_tokens=700)
        arc.log(f"Konsep: {data.logline} (model {result.model}, {result.latency_ms:.0f} ms)")
        return data.model_dump()


class ScriptWriter(Agent):
    key = "script_writer"
    name = "Script Writer"
    role = "Cerita lengkap, dialog, narasi, pembagian scene"
    description = "Menulis naskah: judul, logline, dan scene (narasi + dialog)."

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        research = arc.data("research")
        try:
            count = int(arc.project.settings.get("scene_count") or 3)
        except (TypeError, ValueError):
            count = 3
        count = max(1, min(8, count))
        llm = (await arc.provider("llm"))[1]
        arc.log(f"Menulis naskah dengan {count} scene.")
        system = (
            "You are a script writer for short animated films. Write a complete story with narration "
            f"and dialogue. Write every text value in {arc.language_name()}."
        )
        user = (
            f"Concept: {research.get('concept', '')}\n"
            f"Logline: {research.get('logline', '')}\n"
            f"Tone: {research.get('tone', '')}\n"
            f"Write exactly {count} scenes. Each scene needs a short title, narration of 1-2 sentences, "
            "and 0-2 dialogue lines (character name + line). Keep the story simple, visual, and "
            "suitable for a short video."
        )
        data, result = await llm.generate_structured(system=system, user=user, schema=ScriptData, max_tokens=1200)
        scenes = arc.scenes()
        for index, script_scene in enumerate(data.scenes):
            if index < len(scenes):
                scene = scenes[index]
                spec = scene_spec(scene)
            else:
                scene = Scene(project_id=arc.project.id, order_index=index, spec={}, status="draft")
                arc.db.add(scene)
                spec = SceneSpec()
            spec.title = script_scene.title
            spec.narration = script_scene.narration
            spec.dialogue = [DialogueLine(character=line.character, line=line.line) for line in script_scene.dialogue]
            apply_scene_spec(scene, spec)
        for extra in scenes[len(data.scenes) :]:
            arc.db.delete(extra)
        arc.db.commit()
        arc.log(f"Naskah '{data.title}' selesai: {len(data.scenes)} scene (model {result.model}).")
        return data.model_dump()


class StoryboardDirector(Agent):
    key = "storyboard_director"
    name = "Storyboard Director"
    role = "Storyboard, komposisi, sudut kamera, gerak, suasana"
    description = "Menerjemahkan naskah menjadi storyboard per scene: visual, shot, durasi, SFX, ambience, mood musik."

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        research = arc.data("research")
        style = research.get("visual_style") or "cinematic illustration"
        tone = research.get("tone", "")
        scenes = arc.scenes()
        if not scenes:
            raise ProviderError("Belum ada scene. Jalankan tahap Naskah terlebih dahulu.")
        llm = (await arc.provider("llm"))[1]
        arc.log(f"Menyusun storyboard untuk {len(scenes)} scene (gaya: {style}).")

        async def plan(scene: Scene, spec: SceneSpec) -> StoryboardScene:
            system = (
                "You are a storyboard director for short animated films. Describe each scene as a "
                f"camera-ready storyboard. Write text values in {arc.language_name()}."
            )
            user = (
                f"Scene title: {spec.title}\n"
                f"Narration: {spec.narration}\n"
                f"Story style: {style}\n"
                f"Tone: {tone}\n"
                "Describe: visual (what the camera sees, 1-2 sentences), shot (composition, angle, "
                "movement, mood, lighting), duration_sec (3 to 8), sfx (0-3 sound cues such as rain, "
                "footsteps, wind), ambience, and music_mood (one of calm, happy, sad, tense, epic, "
                "mysterious). Keep the title unchanged."
            )
            data, _ = await llm.generate_structured(system=system, user=user, schema=StoryboardScene, max_tokens=500)
            data.title = spec.title
            return data

        results = await asyncio.gather(*(plan(scene, scene_spec(scene)) for scene in scenes))
        board: list[dict[str, Any]] = []
        for scene, data in zip(scenes, results):
            spec = scene_spec(scene)
            spec.visual = data.visual
            spec.shot = data.shot
            spec.duration_sec = max(2.0, min(12.0, float(data.duration_sec)))
            spec.sfx = [cue for cue in data.sfx if cue][:4]
            spec.ambience = data.ambience
            spec.music_mood = data.music_mood or "calm"
            apply_scene_spec(scene, spec)
            board.append(data.model_dump())
        arc.db.commit()
        arc.log(f"Storyboard selesai untuk {len(board)} scene.")
        return StoryboardData(style=style, aspect_ratio="16:9", scenes=results).model_dump()


class CharacterDesigner(Agent):
    key = "character_designer"
    name = "Character Designer"
    role = "Desain karakter, ciri visual, konsistensi, gambar referensi"
    description = "Merancang karakter (ciri visual, warna, token konsistensi) dan membuat gambar referensi."

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        script = arc.data("script")
        research = arc.data("research")
        style = research.get("visual_style") or "cinematic illustration"
        llm = (await arc.provider("llm"))[1]
        arc.log("Merancang karakter dan token konsistensi.")
        system = (
            "You are a character designer for short animated films. Design a small cast with "
            "consistent, reusable visual traits. Write text values in "
            f"{arc.language_name()}."
        )
        narration = "\n".join(
            f"- {scene.get('title', '')}: {scene.get('narration', '')}" for scene in script.get("scenes", [])
        )
        user = (
            f"Story: {script.get('title', '')}\n"
            f"Logline: {script.get('logline', '')}\n"
            f"Scenes:\n{narration}\n"
            f"Visual style: {style}\n"
            "List 1-3 characters that appear in the story. For each: name, role, description "
            "(1-2 sentences), visual_traits (3-5 short phrases), colors (2-3 color names), "
            "consistency_tokens (3-5 short phrases that must appear in every image prompt), "
            "voice_speaker (integer 1-9) and voice_speed (0.8-1.2)."
        )
        data, result = await llm.generate_structured(system=system, user=user, schema=CharacterData, max_tokens=900)

        existing = {character.name.lower(): character for character in project_characters(arc.db, arc.project.id)}
        characters: list[Character] = []
        for sheet in data.characters:
            character = existing.get(sheet.name.lower())
            if character is None:
                character = Character(project_id=arc.project.id, name=sheet.name, spec={})
                arc.db.add(character)
            if sheet.voice_speaker is not None:
                sheet.voice_speaker = max(1, min(9, int(sheet.voice_speaker)))
            sheet.voice_speed = max(0.7, min(1.4, float(sheet.voice_speed or 1.0)))
            character.spec = sheet.model_dump()
            character.revision = (character.revision or 1) + 1
            characters.append(character)
        arc.db.commit()

        image_key, image = await arc.provider("image")
        references: list[dict[str, Any]] = []
        for character in characters:
            if arc.cancelled:
                raise ProviderError("Dibatalkan oleh pengguna.")
            spec: CharacterSheet = CharacterSheet.model_validate(character.spec)
            prompt = (
                f"{spec.name}, {spec.description}. {', '.join(spec.visual_traits)}. "
                f"Colors: {', '.join(spec.colors)}. {style}. Character reference, full body, plain background."
            )
            out = _unique_path(arc.project.id, "reference", _slug(spec.name), ".png")
            generated = await image.generate(prompt, out_path=out, size=(768, 768), title=spec.name)
            asset = add_asset(
                arc.db,
                project_id=arc.project.id,
                kind="reference",
                path=out,
                name=spec.name,
                group=f"character:{character.id}",
                meta={
                    "character_id": character.id,
                    "ai": bool(generated.meta.get("ai", True)),
                    "prompt": prompt,
                    "adapter": image_key,
                },
                provider=generated.provider,
                model=generated.model,
            )
            references.append({"character_id": character.id, "name": spec.name, "asset_id": asset.id})
            arc.log(f"Gambar referensi {spec.name} dibuat ({generated.provider}).")
        arc.log(f"{len(characters)} karakter dirancang (model {result.model}).")
        return {"characters": [CharacterSheet.model_validate(c.spec).model_dump() for c in characters],
                "references": references, "adapter": image_key}
