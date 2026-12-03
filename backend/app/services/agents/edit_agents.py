"""Agent penyuntingan: Video Editor, Quality Control, dan finalisasi."""

from __future__ import annotations

import asyncio
import difflib
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

import numpy as np

from app.core.storage import storage
from app.schemas.stage_data import EditData, FinalData, QCData, QCIssue
from app.services.agents.base import Agent, AgentRunContext
from app.services.agents.media_agents import split_sentences
from app.services.audio.utils import loop_to_length, read_audio, write_audio
from app.services.project_service import (
    add_asset,
    asset_path,
    current_asset,
    current_assets,
    latest_data,
    scene_spec,
)
from app.services.render.camera import extend_clip
from app.services.render.compose import render_final, timeline
from app.services.render.ffmpeg import RenderError, probe, run, run_logged
from app.services.render.mixer import SAMPLE_RATE, Clip, build_mix
from app.services.render.subtitles import TimedLine, build_ass, build_srt
from app.services.types import NotAvailable, ProviderError

_BLACK = re.compile(r"black_start:([\d.]+) black_end:([\d.]+)")
_MEAN = re.compile(r"mean_volume: (-?[\d.]+) dB")
_MAX = re.compile(r"max_volume: (-?[\d.]+) dB")
_WORD = re.compile(r"[^\w\s]", re.UNICODE)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (text or "item").lower()).strip("_")[:40] or "item"


def _unique_path(project_id: str, kind: str, stem: str, suffix: str) -> Path:
    return storage.allocate(project_id, kind, f"{stem}_{uuid.uuid4().hex[:8]}{suffix}")


def _fit_clip(clip: Path, out: Path, duration: float) -> Path:
    """Panjangkan (membekukan frame terakhir) atau potong klip agar berdurasi ``duration``."""
    info = probe(clip)
    if info.duration + 0.02 < duration:
        return extend_clip(clip, out, target_duration=duration)
    if info.duration - 0.02 > duration:
        run(
            [
                "-i", str(clip), "-t", f"{duration:.3f}", "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
            ]
        )
        return out
    return clip


def _fit_length(samples: np.ndarray, length: int) -> np.ndarray:
    if len(samples) >= length:
        return samples[:length]
    return np.concatenate([samples, np.zeros(length - len(samples), dtype=np.float32)])


def _detect_black(path: Path) -> list[tuple[float, float]]:
    try:
        text = run_logged(
            ["-i", str(path), "-vf", "blackdetect=d=0.4:pix_th=0.08", "-an", "-f", "null", "-"], timeout=900.0
        )
    except RenderError:  # pragma: no cover
        return []
    return [(float(start), float(end)) for start, end in _BLACK.findall(text)]


def _detect_levels(path: Path) -> dict[str, float | None]:
    try:
        text = run_logged(["-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"], timeout=900.0)
    except RenderError:  # pragma: no cover
        return {"mean": None, "max": None}
    mean = _MEAN.search(text)
    peak = _MAX.search(text)
    return {"mean": float(mean.group(1)) if mean else None, "max": float(peak.group(1)) if peak else None}


def _normalize(text: str) -> list[str]:
    return _WORD.sub(" ", (text or "").lower()).split()


def _similarity(expected: str, heard: str) -> float:
    a, b = _normalize(expected), _normalize(heard)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


class VideoEditor(Agent):
    key = "video_editor"
    name = "Video Editor"
    role = "Gabung scene, sinkron audio, subtitle, transisi"
    description = "Menyatukan klip, suara, SFX, musik, transisi, dan subtitle menjadi satu video."

    LEAD_IN = 0.35
    GAP = 0.25
    TAIL = 0.45

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        db, pid = arc.db, arc.project.id
        scenes = arc.scenes()
        if not scenes:
            raise ProviderError("Belum ada scene.")
        width, height = arc.resolution()
        fps = arc.fps()
        transition = str(arc.settings.get("transition", "fade"))
        transition_sec = max(0.0, float(arc.settings.get("transition_sec", 0.5)))
        burn = bool(arc.settings.get("burn_subtitles", True))
        audio_data = arc.data("audio")
        music_gain = float(audio_data.get("music_gain", arc.settings.get("music_gain", 0.22)))
        sfx_gain = float(audio_data.get("sfx_gain", arc.settings.get("sfx_gain", 0.55)))

        # 1. Kumpulkan aset tiap scene
        entries: list[dict[str, Any]] = []
        for scene in scenes:
            spec = scene_spec(scene)
            clip = current_asset(db, pid, "clip", scene.id)
            if clip is None:
                raise ProviderError(
                    f"Scene '{spec.title}' belum memiliki klip video. Jalankan tahap Animasi dulu."
                )
            entries.append(
                {
                    "scene": scene,
                    "spec": spec,
                    "clip": clip,
                    "voices": current_assets(db, pid, "voice", scene.id),
                    "sfx": current_asset(db, pid, "sfx", scene.id),
                    "music": current_asset(db, pid, "music", scene.id),
                }
            )
        arc.log(f"Menyusun {len(entries)} scene dengan transisi '{transition}'.")

        # 2. Jadwalkan suara di dalam tiap scene; durasi scene mengikuti suara bila perlu
        planned = [max(1.0, float(entry["spec"].duration_sec)) for entry in entries]
        overlap = 0.0
        if transition != "cut" and len(entries) > 1:
            overlap = max(0.0, min(transition_sec, min(planned) * 0.4))
        for index, entry in enumerate(entries):
            lead = max(self.LEAD_IN, overlap + 0.15) if index else self.LEAD_IN
            cursor = lead
            lines: list[dict[str, Any]] = []
            for asset in entry["voices"]:
                meta = asset.meta or {}
                duration = float(meta.get("duration") or 0.0)
                if duration <= 0:
                    duration = probe(asset_path(asset)).duration
                lines.append(
                    {
                        "asset": asset,
                        "start": cursor,
                        "end": cursor + duration,
                        "text": meta.get("text", ""),
                        "role": meta.get("role", "narrator"),
                        "character": meta.get("character", ""),
                    }
                )
                cursor += duration + self.GAP
            voice_end = cursor - self.GAP if lines else 0.0
            entry["lines"] = lines
            entry["duration"] = round(max(planned[index], voice_end + self.TAIL), 3)
        durations = [entry["duration"] for entry in entries]
        starts, total = timeline(durations, overlap)

        # 3. Sesuaikan panjang klip dengan durasi scene
        clip_paths: list[Path] = []
        for entry in entries:
            source = asset_path(entry["clip"])
            target = _unique_path(pid, "clip_fit", f"scene{entry['scene'].order_index + 1}", ".mp4")
            clip_paths.append(await asyncio.to_thread(_fit_clip, source, target, entry["duration"]))

        # 4. Susun trek audio
        voice_clips: list[Clip] = []
        sfx_clips: list[Clip] = []
        music_clips: list[Clip] = []
        for entry, start in zip(entries, starts):
            length = int(round(entry["duration"] * SAMPLE_RATE))
            for line in entry["lines"]:
                samples, sample_rate = read_audio(asset_path(line["asset"]))
                voice_clips.append(Clip(start + line["start"], samples, sample_rate))
            if entry["sfx"] is not None:
                samples, sample_rate = read_audio(asset_path(entry["sfx"]))
                sfx_clips.append(Clip(start, _fit_length(samples, length), sample_rate))
            if entry["music"] is not None:
                samples, sample_rate = read_audio(asset_path(entry["music"]))
                music_clips.append(Clip(start, loop_to_length(samples, length), sample_rate))
        mix = await asyncio.to_thread(
            build_mix,
            total_duration=total,
            voice=voice_clips,
            sfx=sfx_clips,
            music=music_clips,
            music_gain=music_gain,
            sfx_gain=sfx_gain,
        )
        mix_path = _unique_path(pid, "edit", "mix", ".wav")
        write_audio(mix_path, mix, SAMPLE_RATE)

        # 5. Subtitle
        timed: list[TimedLine] = []
        for entry, start in zip(entries, starts):
            for line in entry["lines"]:
                text = str(line["text"]).strip()
                if not text:
                    continue
                if line["role"] == "character" and line["character"]:
                    text = f"{line['character']}: {text}"
                begin = start + line["start"]
                end = min(start + line["end"] + 0.15, total)
                if timed and begin < timed[-1].end:
                    timed[-1] = TimedLine(timed[-1].start, begin, timed[-1].text)
                timed.append(TimedLine(begin, end, text))
        srt_path = _unique_path(pid, "edit", "subtitles", ".srt")
        ass_path = _unique_path(pid, "edit", "subtitles", ".ass")
        srt_path.write_text(build_srt(timed), encoding="utf-8")
        ass_path.write_text(build_ass(timed, width=width, height=height), encoding="utf-8")

        # 6. Render
        out = _unique_path(pid, "edit", "edit", ".mp4")
        arc.log(f"Merender video {width}x{height}@{fps} ({total:.1f} dtk, {len(timed)} subtitle).")
        try:
            result = await asyncio.to_thread(
                render_final,
                clips=clip_paths,
                durations=durations,
                audio=mix_path,
                out=out,
                fps=fps,
                size=(width, height),
                transition=transition,
                transition_sec=overlap,
                ass=ass_path if burn else None,
            )
        except RenderError as exc:
            raise ProviderError(f"Render gagal: {exc}") from exc

        asset = add_asset(
            db, project_id=pid, kind="edit", path=out, name="Hasil edit", provider="ffmpeg", model="libx264",
            meta={"ai": False, "duration": result["duration"], "transition": result["transition"],
                  "burn_subtitles": burn, "resolution": f"{width}x{height}", "fps": fps},
        )
        data = EditData(
            resolution=f"{width}x{height}",
            fps=fps,
            transition=result["transition"],
            transition_sec=overlap,
            burn_subtitles=burn,
            subtitle_path=storage.relative(srt_path),
            final_path=storage.relative(out),
            duration_sec=result["duration"],
            scene_durations=durations,
        ).model_dump()
        data.update(
            {
                "asset_id": asset.id,
                "ass_path": storage.relative(ass_path),
                "mix_path": storage.relative(mix_path),
                "starts": starts,
                "subtitle_lines": len(timed),
                "clips": [storage.relative(path) for path in clip_paths],
            }
        )
        arc.log(f"Video hasil edit: {result['duration']:.1f} dtk, {result['size_bytes'] / 1e6:.1f} MB.")
        return data


class QualityControl(Agent):
    key = "quality_control"
    name = "Quality Control"
    role = "Pemeriksaan hasil tiap tahap dan permintaan regenerasi"
    description = (
        "Memeriksa kelengkapan tahap, aset per scene, video hasil edit (resolusi, layar hitam, level audio), "
        "subtitle, dan kecocokan suara dengan teks melalui transkripsi (STT)."
    )

    MAX_STT_LINES = 12
    REQUIRED_STAGES = [
        "research", "script", "storyboard", "characters", "images", "animation", "voice", "audio", "edit",
    ]

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        db, pid = arc.db, arc.project.id
        issues: list[QCIssue] = []
        checks: list[dict[str, Any]] = []
        regenerate: list[dict[str, Any]] = []

        def add(severity: str, stage: str, message: str, *, scene_id: str | None = None, action: str = "") -> None:
            issues.append(QCIssue(severity=severity, stage=stage, scene_id=scene_id, message=message, action=action))

        # A. Kelengkapan tahap
        missing = [key for key in self.REQUIRED_STAGES if not latest_data(db, pid, key)]
        checks.append(
            {
                "name": "Kelengkapan tahap",
                "ok": not missing,
                "detail": "Semua tahap memiliki keluaran" if not missing else f"Belum ada keluaran: {', '.join(missing)}",
            }
        )
        for key in missing:
            add("error", key, f"Tahap {key} belum memiliki keluaran.", action=f"Jalankan tahap {key}.")

        scenes = arc.scenes()
        script = arc.data("script")
        if script and len(script.get("scenes", [])) != len(scenes):
            add(
                "warning", "script",
                f"Jumlah scene di naskah ({len(script.get('scenes', []))}) berbeda dengan daftar scene ({len(scenes)}).",
                action="Jalankan ulang tahap Naskah.",
            )

        # B. Aset per scene
        voice_assets = []
        for scene in scenes:
            spec = scene_spec(scene)
            title = spec.title or f"Scene {scene.order_index + 1}"
            image = current_asset(db, pid, "image", scene.id)
            clip = current_asset(db, pid, "clip", scene.id)
            voices = current_assets(db, pid, "voice", scene.id)
            voice_assets.extend(voices)
            if image is None:
                add("error", "images", f"Scene '{title}' tidak memiliki gambar.", scene_id=scene.id,
                    action="Regenerasi gambar scene ini.")
                regenerate.append({"stage": "images", "scene_id": scene.id, "reason": "gambar belum ada"})
            if clip is None:
                add("error", "animation", f"Scene '{title}' tidak memiliki klip video.", scene_id=scene.id,
                    action="Regenerasi animasi scene ini.")
                regenerate.append({"stage": "animation", "scene_id": scene.id, "reason": "klip belum ada"})
            else:
                info = probe(asset_path(clip))
                if info.duration + 0.1 < spec.duration_sec:
                    add(
                        "warning", "animation",
                        f"Klip scene '{title}' ({info.duration:.1f} dtk) lebih pendek dari rencana "
                        f"({spec.duration_sec:.1f} dtk).",
                        scene_id=scene.id, action="Regenerasi animasi scene ini.",
                    )
            expected = len(split_sentences(spec.narration)) + len(spec.dialogue)
            if expected and len(voices) < expected:
                add("error", "voice", f"Scene '{title}' memiliki {len(voices)} dari {expected} baris suara.",
                    scene_id=scene.id, action="Regenerasi suara scene ini.")
                regenerate.append({"stage": "voice", "scene_id": scene.id, "reason": "baris suara kurang"})
            elif not expected:
                add("info", "script", f"Scene '{title}' tidak memiliki narasi atau dialog.", scene_id=scene.id)
            for asset in voices:
                meta = asset.meta or {}
                duration = float(meta.get("duration") or 0.0)
                text = str(meta.get("text", ""))
                if duration > 0 and text and len(text) / duration > 22:
                    add(
                        "warning", "voice",
                        f"Kecepatan bicara scene '{title}' terlalu cepat ({len(text) / duration:.0f} karakter/dtk).",
                        scene_id=scene.id, action="Regenerasi suara dengan speed lebih rendah.",
                    )

        # C. Video hasil edit
        edit = current_asset(db, pid, "edit")
        if edit is None:
            add("error", "edit", "Belum ada video hasil edit.", action="Jalankan tahap Edit.")
        else:
            path = asset_path(edit)
            info = probe(path)
            checks.append(
                {
                    "name": "Video hasil edit",
                    "ok": info.has_video and info.has_audio and info.duration > 0,
                    "detail": f"{info.width}x{info.height}, {info.duration:.1f} dtk, {info.size_bytes / 1e6:.1f} MB",
                }
            )
            if not info.has_video or info.duration <= 0:
                add("error", "edit", "Video hasil edit tidak memiliki stream video yang valid.")
            if not info.has_audio:
                add("error", "audio", "Video hasil edit tidak memiliki stream audio.")
            expected_size = arc.resolution()
            if (info.width, info.height) != expected_size:
                add(
                    "warning", "edit",
                    f"Resolusi video ({info.width}x{info.height}) berbeda dari pengaturan "
                    f"({expected_size[0]}x{expected_size[1]}).",
                    action="Jalankan ulang tahap Edit.",
                )
            black = await asyncio.to_thread(_detect_black, path)
            checks.append({"name": "Layar hitam", "ok": not black, "detail": f"{len(black)} segmen"})
            for begin, end in black:
                add("warning", "images", f"Layar hitam selama {end - begin:.1f} dtk mulai {begin:.1f} dtk.",
                    action="Periksa gambar scene terkait.")
            levels = await asyncio.to_thread(_detect_levels, path)
            mean, peak = levels["mean"], levels["max"]
            checks.append({"name": "Level audio", "ok": peak is not None and peak > -30, "detail": levels})
            if peak is not None and peak < -30:
                add("error", "audio", f"Audio hampir tidak terdengar (puncak {peak:.1f} dB).",
                    action="Periksa suara, SFX, dan musik.")
            if mean is not None and mean < -45:
                add("warning", "audio", f"Audio terlalu pelan (rata-rata {mean:.1f} dB).")
            if peak is not None and peak > -0.3:
                add("warning", "audio", f"Audio mendekati clipping (puncak {peak:.1f} dB).")

            # D. Subtitle
            edit_data = arc.data("edit")
            subtitle = storage.absolute(edit_data.get("subtitle_path", "")) if edit_data.get("subtitle_path") else None
            cues = subtitle.read_text(encoding="utf-8").count("-->") if subtitle and subtitle.is_file() else 0
            checks.append(
                {
                    "name": "Subtitle",
                    "ok": cues >= len(voice_assets),
                    "detail": f"{cues} cue untuk {len(voice_assets)} baris suara",
                }
            )
            if voice_assets and cues < len(voice_assets):
                add("warning", "edit", f"Subtitle hanya memiliki {cues} cue untuk {len(voice_assets)} baris suara.",
                    action="Jalankan ulang tahap Edit.")

        # E. Kecocokan suara dengan teks (STT)
        try:
            stt_key, stt = await arc.provider("stt")
        except (NotAvailable, ProviderError):
            stt_key, stt = "", None
        transcripts: list[dict[str, Any]] = []
        if stt is None:
            add("info", "voice", "Pemeriksaan transkripsi (STT) dilewati: adapter STT tidak tersedia.")
            checks.append({"name": "Transkripsi suara", "ok": False, "detail": "Dilewati"})
        else:
            selected = voice_assets[: self.MAX_STT_LINES]
            arc.log(f"Memeriksa {len(selected)} baris suara dengan transkripsi ({stt_key}).")
            for asset in selected:
                if arc.cancelled:
                    raise ProviderError("Dibatalkan oleh pengguna.")
                meta = asset.meta or {}
                text = str(meta.get("text", ""))
                try:
                    heard = await stt.transcribe(
                        asset_path(asset), lang=meta.get("lang") or arc.language_code(), word_timestamps=False
                    )
                except (ProviderError, NotAvailable) as exc:
                    add("info", "voice", f"Transkripsi dilewati: {exc}")
                    break
                ratio = _similarity(text, heard.text)
                transcripts.append(
                    {
                        "asset_id": asset.id,
                        "scene_id": asset.scene_id,
                        "expected": text,
                        "heard": heard.text,
                        "similarity": round(ratio, 3),
                    }
                )
                if ratio < 0.4:
                    add(
                        "warning", "voice",
                        f"Suara tidak sesuai teks (kemiripan {ratio:.0%}): '{text[:40]}' → '{heard.text[:40]}'.",
                        scene_id=asset.scene_id, action="Regenerasi suara scene ini.",
                    )
                    regenerate.append(
                        {"stage": "voice", "scene_id": asset.scene_id, "reason": "transkripsi tidak sesuai"}
                    )
            checks.append(
                {
                    "name": "Transkripsi suara",
                    "ok": True,
                    "detail": f"{len(transcripts)} baris diperiksa",
                    "items": transcripts,
                }
            )

        penalty = sum({"error": 25, "warning": 8, "info": 2}.get(issue.severity, 5) for issue in issues)
        score = max(0.0, 100.0 - penalty)
        passed = not any(issue.severity == "error" for issue in issues)
        arc.log(
            f"QC selesai: skor {score:.0f}, {'lolos' if passed else 'perlu perbaikan'} ({len(issues)} temuan)."
        )
        return QCData(
            passed=passed, score=score, issues=issues, checks=checks, regenerate=regenerate
        ).model_dump()


class Finalizer:
    """Penangan tahap "Video Final" (bukan agent LLM)."""

    key = "finalizer"
    name = "Finalizer"
    role = "Menandai video final setelah lolos QC"
    description = "Menyalin video hasil edit yang lolos QC menjadi video final proyek."
    stage = "final"

    async def execute(self, arc: AgentRunContext) -> dict[str, Any]:
        db, pid = arc.db, arc.project.id
        qc = arc.data("qc")
        if qc and not qc.get("passed", True):
            raise ProviderError("Video belum lolos QC. Perbaiki temuan lalu jalankan ulang Edit dan QC.")
        edit = current_asset(db, pid, "edit")
        if edit is None:
            raise ProviderError("Belum ada video hasil edit. Jalankan tahap Edit dulu.")
        out = _unique_path(pid, "final", "final", ".mp4")
        await asyncio.to_thread(shutil.copy2, asset_path(edit), out)
        info = probe(out)
        asset = add_asset(
            db, project_id=pid, kind="final", path=out, name="Video final", provider="ffmpeg", model="libx264",
            meta={"ai": False, "duration": info.duration, "source_asset_id": edit.id, "qc_score": qc.get("score")},
        )
        arc.log(f"Video final siap: {info.duration:.1f} dtk, {info.size_bytes / 1e6:.1f} MB.")
        return FinalData(
            asset_id=asset.id,
            path=storage.relative(out),
            duration_sec=info.duration,
            resolution=f"{info.width}x{info.height}",
            size_bytes=info.size_bytes,
            qc_passed=bool(qc.get("passed", True)),
        ).model_dump()
