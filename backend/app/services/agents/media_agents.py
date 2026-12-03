"""Agent media: Image Generator, Animation Director, Voice Director, Sound Designer."""

from __future__ import annotations

import asyncio
import hashlib
import re
import uuid
from pathlib import Path
from typing import Any

from app.core.storage import storage
from app.models.orm import Scene
from app.schemas.stage_data import (
    AnimationPlan,
    AnimationPlanData,
    AudioData,
    CameraMove,
    ImagePrompt,
    ImagePromptsData,
    SceneSpec,
    VoiceData,
    VoiceLine,
)
from app.services.agents.base import Agent, AgentRunContext
from app.services.audio.utils import trim_silence, write_audio
from app.services.project_service import (
    add_asset,
    apply_scene_spec,
    asset_path,
    characters_in_scene,
    character_tokens,
    current_asset,
    project_characters,
    reference_paths,
    scene_spec,
)
from app.services.types import ProviderError

_SENTENCE = re.compile(r"(?<=[.!?…])\s+")
_DIRECTIONS = {"in", "out", "left", "right", "up", "down", "static"}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (text or "item").lower()).strip("_")[:40] or "item"


def _unique_path(project_id: str, kind: str, stem: str, suffix: str) -> Path:
    return storage.allocate(project_id, kind, f"{stem}_{uuid.uuid4().hex[:8]}{suffix}")


def _scene_seed(scene: Scene) -> int:
    return int(hashlib.sha1(f"{scene.id}:{scene.revision}".encode()).hexdigest()[:8], 16)


def split_sentences(text: str) -> list[str]:
    parts = [part.strip() for part in _SENTENCE.split(text or "") if part.strip()]
    if not parts and (text or "").strip():
        parts = [(text or "").strip()]
    return parts


class ImageGenerator(Agent):
    key = "image_generator"
    name = "Image Generator"
    role = "Gambar dari storyboard"
    description = "Menyusun prompt gambar per scene (dengan token konsistensi karakter) lalu memanggil model image generation."

    async def _prompt(self, arc: AgentRunContext, llm, spec: SceneSpec, style: str, characters) -> ImagePrompt:
        system = (
            "You are an image prompt engineer for text-to-image models. Write one vivid image prompt "
            "in English and a short negative prompt."
        )
        cast = "; ".join(f"{c.name}: {', '.join(character_tokens(c))}" for c in characters) or "none"
        user = (
            f"Scene: {spec.title}\nVisual: {spec.visual}\n"
            f"Composition: {spec.shot.composition}\nAngle: {spec.shot.angle}\nLighting: {spec.shot.lighting}\n"
            f"Style: {style}\nCharacters (keep their traits): {cast}\n"
            "Write the image prompt (max 60 words) and negative_prompt (max 12 words)."
        )
        data, _ = await llm.generate_structured(system=system, user=user, schema=ImagePrompt, max_tokens=350)
        data.title = spec.title
        return data

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        scenes = arc.scenes()
        if not scenes:
            raise ProviderError("Belum ada scene. Jalankan tahap Naskah terlebih dahulu.")
        research = arc.data("research")
        style = research.get("visual_style") or "cinematic illustration"
        image_key, image = await arc.provider("image")
        llm = (await arc.provider("llm"))[1]
        arc.log(f"Membuat gambar untuk {len(scenes)} scene dengan adapter '{image_key}'.")

        async def one(scene: Scene):
            spec = scene_spec(scene)
            characters = characters_in_scene(arc.db, arc.project.id, spec)
            prompt = await self._prompt(arc, llm, spec, style, characters)
            references = reference_paths(arc.db, arc.project.id, [c.id for c in characters])
            out = _unique_path(arc.project.id, "image", f"scene{scene.order_index + 1}", ".png")
            result = await image.generate(
                prompt.prompt, out_path=out, negative_prompt=prompt.negative_prompt, references=references,
                size=arc.resolution(), seed=spec.seed, title=spec.title,
            )
            return scene, spec, prompt, result, [c.name for c in characters]

        results = await asyncio.gather(*(one(scene) for scene in scenes))
        prompts: list[dict[str, Any]] = []
        assets: dict[str, str] = {}
        for scene, spec, prompt, result, names in results:
            spec.image_prompt = prompt.prompt
            spec.negative_prompt = prompt.negative_prompt
            apply_scene_spec(scene, spec)
            asset = add_asset(
                arc.db, project_id=arc.project.id, kind="image", path=result.path, scene_id=scene.id,
                name=spec.title, provider=result.provider, model=result.model,
                meta={"ai": bool(result.meta.get("ai", True)), "prompt": prompt.prompt,
                      "negative_prompt": prompt.negative_prompt, "seed": spec.seed, "characters": names,
                      "adapter": image_key, "width": result.width, "height": result.height},
            )
            prompts.append(prompt.model_dump())
            assets[scene.id] = asset.id
            arc.log(f"Gambar scene '{spec.title}' dibuat ({result.provider}/{result.model}).")
        arc.db.commit()
        data = ImagePromptsData(prompts=[prompt for _, _, prompt, _, _ in results]).model_dump()
        data["assets"] = assets
        data["adapter"] = image_key
        return data

    async def run_scene(self, arc: AgentRunContext, scene: Scene, overrides: dict[str, Any]) -> dict[str, Any]:
        spec = scene_spec(scene)
        image_key, image = await arc.provider("image", overrides.get("model"))
        prompt = (overrides.get("prompt") or spec.image_prompt or "").strip()
        negative = overrides.get("negative_prompt")
        if not prompt:
            research = arc.data("research")
            prompt_data = await self._prompt(
                arc, (await arc.provider("llm"))[1], spec, research.get("visual_style") or "cinematic illustration",
                characters_in_scene(arc.db, arc.project.id, spec),
            )
            prompt = prompt_data.prompt
            negative = negative or prompt_data.negative_prompt
        if overrides.get("seed") is not None:
            spec.seed = int(overrides["seed"])
        spec.image_prompt = prompt
        spec.negative_prompt = negative or ""
        characters = characters_in_scene(arc.db, arc.project.id, spec)
        out = _unique_path(arc.project.id, "image", f"scene{scene.order_index + 1}", ".png")
        result = await image.generate(
            prompt, out_path=out, negative_prompt=spec.negative_prompt,
            references=reference_paths(arc.db, arc.project.id, [c.id for c in characters]),
            size=arc.resolution(), seed=spec.seed, title=spec.title,
        )
        apply_scene_spec(scene, spec)
        asset = add_asset(
            arc.db, project_id=arc.project.id, kind="image", path=result.path, scene_id=scene.id,
            name=spec.title, provider=result.provider, model=result.model,
            meta={"ai": bool(result.meta.get("ai", True)), "prompt": prompt, "negative_prompt": spec.negative_prompt,
                  "seed": spec.seed, "characters": [c.name for c in characters], "adapter": image_key,
                  "width": result.width, "height": result.height},
        )
        arc.db.commit()
        arc.log(f"Gambar scene '{spec.title}' dibuat ulang ({result.provider}/{result.model}).")
        return {"scene_id": scene.id, "asset_id": asset.id, "prompt": prompt, "adapter": image_key}


class AnimationDirector(Agent):
    key = "animation_director"
    name = "Animation Director"
    role = "Gambar menjadi animasi (I2V/T2V), durasi, dan gerakan"
    description = "Merencanakan gerak kamera/animasi per scene lalu memanggil adapter video."

    async def _plan(self, arc: AgentRunContext, llm, spec: SceneSpec) -> AnimationPlan:
        system = (
            "You are an animation director. Choose a camera motion for a still image and describe "
            "the motion in a short prompt."
        )
        user = (
            f"Scene: {spec.title}\nVisual: {spec.visual}\n"
            f"Storyboard camera movement: {spec.shot.movement}\nMood: {spec.shot.mood}\n"
            "Return: title (unchanged), animation_prompt (max 30 words), direction (one of in, out, "
            "left, right, up, down, static), strength (0.05 to 0.3)."
        )
        data, _ = await llm.generate_structured(system=system, user=user, schema=AnimationPlan, max_tokens=300)
        data.title = spec.title
        if data.direction not in _DIRECTIONS:
            data.direction = "in"
        data.strength = max(0.03, min(0.35, float(data.strength)))
        return data

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        scenes = arc.scenes()
        if not scenes:
            raise ProviderError("Belum ada scene.")
        video_key, video = await arc.provider("video")
        llm = (await arc.provider("llm"))[1]
        sources: list[tuple[Scene, SceneSpec, Path]] = []
        for scene in scenes:
            spec = scene_spec(scene)
            image = current_asset(arc.db, arc.project.id, "image", scene.id)
            if image is None:
                raise ProviderError(f"Scene '{spec.title}' belum memiliki gambar. Jalankan tahap Gambar dulu.")
            sources.append((scene, spec, asset_path(image)))
        arc.log(f"Merencanakan animasi {len(scenes)} scene dengan adapter '{video_key}'.")
        plans = await asyncio.gather(*(self._plan(arc, llm, spec) for _, spec, _ in sources))

        async def animate(item, plan: AnimationPlan):
            scene, spec, image_path = item
            camera = CameraMove(direction=plan.direction, strength=plan.strength)
            out = _unique_path(arc.project.id, "clip", f"scene{scene.order_index + 1}", ".mp4")
            result = await video.animate(
                image_path, out_path=out, prompt=plan.animation_prompt, duration=spec.duration_sec,
                fps=arc.fps(), size=arc.resolution(), camera=camera, seed=spec.seed,
            )
            return scene, spec, plan, result

        results = await asyncio.gather(*(animate(item, plan) for item, plan in zip(sources, plans)))
        assets: dict[str, str] = {}
        for scene, spec, plan, result in results:
            spec.camera = CameraMove(direction=plan.direction, strength=plan.strength)
            spec.animation_prompt = plan.animation_prompt
            apply_scene_spec(scene, spec)
            asset = add_asset(
                arc.db, project_id=arc.project.id, kind="clip", path=result.path, scene_id=scene.id,
                name=spec.title, provider=result.provider, model=result.model,
                meta={"ai": bool(result.meta.get("ai", True)), "animation_prompt": plan.animation_prompt,
                      "direction": plan.direction, "strength": plan.strength, "duration": result.duration,
                      "adapter": video_key},
            )
            assets[scene.id] = asset.id
            arc.log(f"Klip scene '{spec.title}' dibuat ({result.provider}, {result.duration:.1f} dtk).")
        arc.db.commit()
        data = AnimationPlanData(plans=[plan for _, _, plan, _ in results]).model_dump()
        data["assets"] = assets
        data["adapter"] = video_key
        return data

    async def run_scene(self, arc: AgentRunContext, scene: Scene, overrides: dict[str, Any]) -> dict[str, Any]:
        spec = scene_spec(scene)
        video_key, video = await arc.provider("video", overrides.get("model"))
        image = current_asset(arc.db, arc.project.id, "image", scene.id)
        if image is None:
            raise ProviderError(f"Scene '{spec.title}' belum memiliki gambar. Jalankan tahap Gambar dulu.")
        prompt = (overrides.get("animation_prompt") or spec.animation_prompt or "").strip()
        if not prompt:
            plan = await self._plan(arc, (await arc.provider("llm"))[1], spec)
            prompt = plan.animation_prompt
            spec.camera = CameraMove(direction=plan.direction, strength=plan.strength)
        if overrides.get("duration_sec") is not None:
            spec.duration_sec = max(1.0, min(60.0, float(overrides["duration_sec"])))
        spec.animation_prompt = prompt
        out = _unique_path(arc.project.id, "clip", f"scene{scene.order_index + 1}", ".mp4")
        result = await video.animate(
            asset_path(image), out_path=out, prompt=prompt, duration=spec.duration_sec, fps=arc.fps(),
            size=arc.resolution(), camera=spec.camera, seed=spec.seed,
        )
        apply_scene_spec(scene, spec)
        asset = add_asset(
            arc.db, project_id=arc.project.id, kind="clip", path=result.path, scene_id=scene.id,
            name=spec.title, provider=result.provider, model=result.model,
            meta={"ai": bool(result.meta.get("ai", True)), "animation_prompt": prompt,
                  "direction": spec.camera.direction, "strength": spec.camera.strength,
                  "duration": result.duration, "adapter": video_key},
        )
        arc.db.commit()
        arc.log(f"Klip scene '{spec.title}' dibuat ulang ({result.provider}).")
        return {"scene_id": scene.id, "asset_id": asset.id, "adapter": video_key}


class VoiceDirector(Agent):
    key = "voice_director"
    name = "Voice Director"
    role = "Narator, dialog karakter, karakteristik suara (TTS)"
    description = "Menugaskan suara untuk narator dan karakter, lalu mensintesis setiap baris dengan adapter TTS."

    def _assignments(self, arc: AgentRunContext) -> dict[str, dict[str, Any]]:
        assignments: dict[str, dict[str, Any]] = {}
        for index, character in enumerate(project_characters(arc.db, arc.project.id)):
            spec = character.spec or {}
            speaker = spec.get("voice_speaker")
            assignments[character.name.lower()] = {
                "speaker": int(speaker) if isinstance(speaker, int) and 0 <= speaker <= 20 else index + 1,
                "speed": float(spec.get("voice_speed") or 1.0),
                "name": character.name,
            }
        return assignments

    def _lines(self, arc: AgentRunContext, spec: SceneSpec, assignments: dict[str, dict[str, Any]],
               overrides: dict[str, Any] | None = None) -> list[VoiceLine]:
        narrator_speaker = int(arc.settings.get("narrator_speaker", 0))
        narrator_speed = float(arc.settings.get("narrator_speed", 1.0))
        overrides = overrides or {}
        if overrides.get("speaker") is not None:
            narrator_speaker = int(overrides["speaker"])
        if overrides.get("speed") is not None:
            narrator_speed = max(0.5, min(2.0, float(overrides["speed"])))
        lines: list[VoiceLine] = []
        for sentence in split_sentences(spec.narration):
            lines.append(VoiceLine(role="narrator", text=sentence, speaker=narrator_speaker,
                                   speed=narrator_speed, lang=arc.language_code()))
        for dialogue in spec.dialogue:
            assignment = assignments.get(dialogue.character.lower(), {})
            lines.append(VoiceLine(
                role="character", character=dialogue.character, text=dialogue.line,
                speaker=int(assignment.get("speaker", 1)), speed=float(assignment.get("speed", 1.0)),
                lang=arc.language_code(),
            ))
        return lines

    async def _synthesize_all(self, arc: AgentRunContext, tts, jobs: list[tuple[Scene, int, VoiceLine]], lang: str):
        async def one(line: VoiceLine):
            result = await tts.synthesize(line.text, speaker=line.speaker, speed=line.speed, lang=lang)
            samples = trim_silence(result.samples, result.sample_rate)
            if len(samples) == 0:
                raise ProviderError(f"TTS mengembalikan audio kosong untuk: {line.text[:40]!r}")
            return samples, result

        return await asyncio.gather(*(one(line) for _, _, line in jobs))

    def _store(self, arc: AgentRunContext, jobs, synthesized, tts_key: str) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for (scene, index, line), (samples, result) in zip(jobs, synthesized):
            out = _unique_path(arc.project.id, "voice", f"scene{scene.order_index + 1}_line{index + 1}", ".wav")
            write_audio(out, samples, result.sample_rate)
            duration = round(len(samples) / float(result.sample_rate), 3)
            asset = add_asset(
                arc.db, project_id=arc.project.id, kind="voice", path=out, scene_id=scene.id,
                name=line.text[:80], provider=result.provider, model=result.model,
                group=f"line:{index}",
                meta={"line_index": index, "role": line.role, "character": line.character, "text": line.text,
                      "speaker": line.speaker, "speed": line.speed, "lang": line.lang, "duration": duration,
                      "ai": True, "adapter": tts_key},
            )
            records.append({"scene_id": scene.id, "scene_order": scene.order_index, "line_index": index,
                            "role": line.role, "character": line.character, "text": line.text,
                            "speaker": line.speaker, "speed": line.speed, "asset_id": asset.id,
                            "duration": duration})
        return records

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        scenes = arc.scenes()
        if not scenes:
            raise ProviderError("Belum ada scene.")
        tts_key, tts = await arc.provider("tts")
        lang = str(arc.settings.get("tts_lang") or arc.language_code())
        assignments = self._assignments(arc)
        jobs: list[tuple[Scene, int, VoiceLine]] = []
        plan: list[tuple[Scene, SceneSpec, list[VoiceLine]]] = []
        for scene in scenes:
            spec = scene_spec(scene)
            lines = self._lines(arc, spec, assignments)
            plan.append((scene, spec, lines))
            jobs.extend((scene, index, line) for index, line in enumerate(lines))
        if not jobs:
            raise ProviderError("Tidak ada narasi atau dialog untuk disintesis.")
        arc.log(f"Mensintesis {len(jobs)} baris suara dengan adapter '{tts_key}' (bahasa {lang}).")
        synthesized = await self._synthesize_all(arc, tts, jobs, lang)
        records = self._store(arc, jobs, synthesized, tts_key)
        for scene, spec, lines in plan:
            spec.voice_lines = lines
            apply_scene_spec(scene, spec)
        arc.db.commit()
        arc.log(f"{len(records)} baris suara selesai.")
        data = VoiceData(
            narrator_speaker=int(arc.settings.get("narrator_speaker", 0)),
            narrator_speed=float(arc.settings.get("narrator_speed", 1.0)),
            assignments=assignments,
            lines=records,
        ).model_dump()
        data["adapter"] = tts_key
        data["lang"] = lang
        return data

    async def run_scene(self, arc: AgentRunContext, scene: Scene, overrides: dict[str, Any]) -> dict[str, Any]:
        tts_key, tts = await arc.provider("tts", overrides.get("model"))
        lang = str(arc.settings.get("tts_lang") or arc.language_code())
        spec = scene_spec(scene)
        lines = self._lines(arc, spec, self._assignments(arc), overrides)
        if not lines:
            raise ProviderError(f"Scene '{spec.title}' tidak memiliki narasi atau dialog.")
        jobs = [(scene, index, line) for index, line in enumerate(lines)]
        arc.log(f"Mensintesis ulang {len(jobs)} baris suara scene '{spec.title}'.")
        synthesized = await self._synthesize_all(arc, tts, jobs, lang)
        records = self._store(arc, jobs, synthesized, tts_key)
        spec.voice_lines = lines
        apply_scene_spec(scene, spec)
        arc.db.commit()
        return {"scene_id": scene.id, "lines": records, "adapter": tts_key}


class SoundDesigner(Agent):
    key = "sound_designer"
    name = "Sound Designer"
    role = "SFX, ambience, musik latar"
    description = "Membuat alas suara (SFX + ambience) dan musik latar untuk setiap scene."

    async def _one(self, arc: AgentRunContext, scene: Scene, sfx, music):
        """Hasilkan SFX (opsional) dan musik untuk satu scene.

        Mengembalikan ``(scene, spec, cues, sfx_path, sfx_result, music_path, music_result)``.
        ``AudioResult`` tidak membawa path, jadi path dikembalikan terpisah.
        """
        spec = scene_spec(scene)
        cues = list(dict.fromkeys([*spec.sfx, *([spec.ambience] if spec.ambience else [])]))
        seed = _scene_seed(scene)
        sfx_path = sfx_result = None
        if cues:
            sfx_path = _unique_path(arc.project.id, "sfx", f"scene{scene.order_index + 1}", ".wav")
            sfx_result = await sfx.generate(cues, spec.duration_sec, sfx_path, seed=seed)
        music_path = _unique_path(arc.project.id, "music", f"scene{scene.order_index + 1}", ".wav")
        music_result = await music.generate(spec.music_mood or "calm", spec.duration_sec, music_path, seed=seed)
        return scene, spec, cues, sfx_path, sfx_result, music_path, music_result

    def _store(self, arc: AgentRunContext, scene: Scene, spec: SceneSpec, cues: list[str],
               sfx_path: Path | None, sfx_result, music_path: Path, music_result,
               sfx_key: str, music_key: str) -> dict[str, str]:
        asset_ids: dict[str, str] = {}
        if sfx_result is not None and sfx_path is not None:
            asset = add_asset(
                arc.db, project_id=arc.project.id, kind="sfx", path=sfx_path, scene_id=scene.id,
                name=f"SFX {spec.title}", provider=sfx_result.provider, model=sfx_result.model,
                meta={"ai": bool(sfx_result.meta.get("ai", False)), "cues": cues,
                      "duration": round(sfx_result.duration, 3), "adapter": sfx_key},
            )
            asset_ids["sfx"] = asset.id
        asset = add_asset(
            arc.db, project_id=arc.project.id, kind="music", path=music_path, scene_id=scene.id,
            name=f"Musik {spec.title}", provider=music_result.provider, model=music_result.model,
            meta={"ai": bool(music_result.meta.get("ai", False)), "mood": spec.music_mood,
                  "duration": round(music_result.duration, 3), "adapter": music_key},
        )
        asset_ids["music"] = asset.id
        return asset_ids

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        scenes = arc.scenes()
        if not scenes:
            raise ProviderError("Belum ada scene.")
        sfx_key, sfx = await arc.provider("sfx")
        music_key, music = await arc.provider("music")
        arc.log(f"Membuat SFX ('{sfx_key}') dan musik ('{music_key}') untuk {len(scenes)} scene.")
        results = await asyncio.gather(*(self._one(arc, scene, sfx, music) for scene in scenes))
        ambience: dict[str, str] = {}
        sfx_data: dict[str, list[dict[str, Any]]] = {}
        music_mood: dict[str, str] = {}
        for scene, spec, cues, sfx_path, sfx_result, music_path, music_result in results:
            asset_ids = self._store(
                arc, scene, spec, cues, sfx_path, sfx_result, music_path, music_result, sfx_key, music_key
            )
            ambience[scene.id] = spec.ambience
            sfx_data[scene.id] = [{"cues": cues, "asset_id": asset_ids["sfx"]}] if "sfx" in asset_ids else []
            music_mood[scene.id] = spec.music_mood
            arc.log(f"Audio scene '{spec.title}' selesai.")
        data = AudioData(
            ambience=ambience, sfx=sfx_data, music_mood=music_mood,
            music_gain=float(arc.settings.get("music_gain", 0.22)),
            sfx_gain=float(arc.settings.get("sfx_gain", 0.55)),
        ).model_dump()
        data["adapters"] = {"sfx": sfx_key, "music": music_key}
        return data

    async def run_scene(self, arc: AgentRunContext, scene: Scene, overrides: dict[str, Any]) -> dict[str, Any]:
        sfx_key, sfx = await arc.provider("sfx", overrides.get("model"))
        music_key, music = await arc.provider("music")
        _, spec, cues, sfx_path, sfx_result, music_path, music_result = await self._one(arc, scene, sfx, music)
        asset_ids = self._store(
            arc, scene, spec, cues, sfx_path, sfx_result, music_path, music_result, sfx_key, music_key
        )
        arc.log(f"Audio scene '{spec.title}' dibuat ulang.")
        return {"scene_id": scene.id, "assets": asset_ids}
