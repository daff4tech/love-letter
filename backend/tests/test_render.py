"""Uji unit lapisan render: subtitle, mixer, kamera, kartu prosedural, dan penyusunan akhir."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from app.schemas.stage_data import CameraMove
from app.services.audio.utils import write_audio
from app.services.image.procedural import LABEL, render_card
from app.services.render.camera import extend_clip, kenburns
from app.services.render.compose import render_final, timeline
from app.services.render.ffmpeg import has_filter, probe
from app.services.render.mixer import Clip, build_mix
from app.services.render.subtitles import TimedLine, build_ass, build_srt, wrap


def test_timeline_overlap():
    starts, total = timeline([4.0, 3.0, 2.0], 0.5)
    assert starts == [0.0, 3.5, 6.0]
    assert total == 8.0  # 9.0 - (3 - 1) * 0.5
    starts, total = timeline([4.0], 0.5)
    assert starts == [0.0]
    assert total == 4.0


def test_subtitles():
    lines = [TimedLine(0.0, 1.5, "Halo dunia"), TimedLine(2.0, 3.0, "Baris kedua")]
    srt = build_srt(lines)
    assert "00:00:00,000 --> 00:00:01,500" in srt
    assert srt.startswith("1\n")
    ass = build_ass(lines, width=640, height=360)
    assert "PlayResX: 640" in ass
    assert "Dialogue: 0,0:00:00.00,0:00:01.50" in ass
    assert wrap("kata " * 60, width=20, max_lines=2).count("\n") == 1
    assert wrap("   ") == ""


def test_mixer_ducks_music_under_voice():
    sample_rate = 44100
    music = np.full(sample_rate * 2, 0.5, dtype=np.float32)
    voice = np.full(sample_rate, 0.05, dtype=np.float32)
    without = build_mix(total_duration=2.0, voice=[], sfx=[], music=[Clip(0.0, music, sample_rate)])
    with_voice = build_mix(
        total_duration=2.0, voice=[Clip(0.5, voice, sample_rate)], sfx=[], music=[Clip(0.0, music, sample_rate)]
    )
    assert abs(float(np.max(without)) - 0.11) < 0.01  # 0.5 * music_gain 0.22
    assert abs(float(np.max(with_voice[: int(0.3 * sample_rate)])) - 0.11) < 0.01
    assert float(np.max(with_voice[int(0.7 * sample_rate) : int(1.4 * sample_rate)])) < 0.10


def test_mixer_limits_peaks():
    sample_rate = 44100
    loud = np.full(sample_rate, 2.0, dtype=np.float32)
    mix = build_mix(total_duration=1.0, voice=[Clip(0.0, loud, sample_rate)], sfx=[], music=[])
    assert float(np.max(np.abs(mix))) <= 0.96


def test_kenburns_extend_and_render_final(tmp_path: Path):
    assert has_filter("zoompan") and has_filter("xfade") and has_filter("subtitles")
    card = render_card(
        prompt="Seekor kucing kecil di kota yang hujan.", out_path=tmp_path / "card.png",
        size=(320, 240), title="Scene 1", seed=1,
    )
    assert card.is_file()
    assert LABEL  # kartu prosedural selalu diberi label "bukan AI"

    clip = kenburns(
        card, tmp_path / "clip.mp4", duration=1.0, fps=12, size=(320, 240),
        move=CameraMove(direction="in", strength=0.1),
    )
    info = probe(clip)
    assert info.has_video and (info.width, info.height) == (320, 240)
    assert abs(info.duration - 1.0) < 0.15

    extended = extend_clip(clip, tmp_path / "long.mp4", target_duration=2.0)
    assert abs(probe(extended).duration - 2.0) < 0.15
    assert extend_clip(extended, tmp_path / "same.mp4", target_duration=1.5) == extended

    audio = write_audio(tmp_path / "mix.wav", np.zeros(44100 * 2, dtype=np.float32), 44100)
    ass = tmp_path / "sub.ass"
    ass.write_text(build_ass([TimedLine(0.0, 1.0, "Halo")], width=320, height=240), encoding="utf-8")
    result = render_final(
        clips=[clip, clip], durations=[1.0, 1.0], audio=audio, out=tmp_path / "final.mp4",
        fps=12, size=(320, 240), transition="fade", transition_sec=0.25, ass=ass,
    )
    assert result["duration"] > 1.5
    assert result["transition"] == "fade"
    final = probe(result["path"])
    assert final.has_audio and final.vcodec == "h264" and final.acodec == "aac"


def test_render_final_cut_transition(tmp_path: Path):
    card = render_card(prompt="Uji", out_path=tmp_path / "card.png", size=(160, 120), title="Uji")
    clip = kenburns(card, tmp_path / "clip.mp4", duration=0.5, fps=12, size=(160, 120))
    audio = write_audio(tmp_path / "mix.wav", np.zeros(44100, dtype=np.float32), 44100)
    result = render_final(
        clips=[clip, clip], durations=[0.5, 0.5], audio=audio, out=tmp_path / "cut.mp4",
        fps=12, size=(160, 120), transition="cut",
    )
    assert result["transition"] == "cut"
    assert abs(result["duration"] - 1.0) < 0.2
