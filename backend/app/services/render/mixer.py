"""Mixing audio (NumPy): penempatan suara, SFX, musik dengan ducking, dan limiter."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.services.audio.utils import envelope, resample, soft_limit

SAMPLE_RATE = 44100


@dataclass(slots=True)
class Clip:
    start: float
    samples: np.ndarray
    sample_rate: int
    gain: float = 1.0


def _to_rate(clip: Clip, sample_rate: int) -> np.ndarray:
    samples = np.asarray(clip.samples, dtype=np.float32)
    if clip.sample_rate != sample_rate and len(samples):
        samples = resample(samples, clip.sample_rate, sample_rate)
    return samples


def _place(track: np.ndarray, samples: np.ndarray, start: float, sample_rate: int, gain: float) -> None:
    begin = int(round(start * sample_rate))
    if begin < 0:
        samples = samples[-begin:]
        begin = 0
    end = min(len(track), begin + len(samples))
    if end <= begin:
        return
    track[begin:end] += samples[: end - begin] * gain


def build_mix(
    *,
    total_duration: float,
    voice: list[Clip],
    sfx: list[Clip],
    music: list[Clip],
    music_gain: float = 0.22,
    sfx_gain: float = 0.55,
    duck_depth: float = 0.65,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Kembalikan trek mono float32 sepanjang ``total_duration`` detik."""
    length = max(1, int(round(total_duration * sample_rate)))
    voice_track = np.zeros(length, dtype=np.float32)
    sfx_track = np.zeros(length, dtype=np.float32)
    music_track = np.zeros(length, dtype=np.float32)

    for clip in voice:
        _place(voice_track, _to_rate(clip, sample_rate), clip.start, sample_rate, clip.gain)
    for clip in sfx:
        _place(sfx_track, _to_rate(clip, sample_rate), clip.start, sample_rate, clip.gain * sfx_gain)
    for clip in music:
        _place(music_track, _to_rate(clip, sample_rate), clip.start, sample_rate, clip.gain * music_gain)

    # Ducking: kurangi musik (dan sedikit SFX) ketika suara narator/dialog aktif.
    if len(voice_track) and (len(music) or len(sfx)):
        env = envelope(voice_track, sample_rate, window=0.08)
        level = np.clip(env / 0.05, 0.0, 1.0)
        smooth = max(1, int(0.25 * sample_rate))
        kernel = np.ones(smooth, dtype=np.float32) / smooth
        level = np.convolve(level, kernel, mode="same")
        music_track *= (1.0 - duck_depth * level).astype(np.float32)
        sfx_track *= (1.0 - 0.35 * duck_depth * level).astype(np.float32)

    mix = voice_track + sfx_track + music_track
    peak = float(np.max(np.abs(mix))) if len(mix) else 0.0
    if peak > 0.98:
        mix = soft_limit(mix, ceiling=0.95)
    # Fade keluar sangat pendek di akhir agar tidak ada bunyi klik.
    tail = min(len(mix), int(0.05 * sample_rate))
    if tail > 1:
        mix[-tail:] *= np.linspace(1.0, 0.0, tail, dtype=np.float32)
    return mix.astype(np.float32)
