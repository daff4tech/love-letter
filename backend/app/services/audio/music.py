"""Synth musik prosedural (bukan AI).

Menghasilkan musik latar sederhana: pad (additive), arpeggio, bass, kick, dan
hat, dengan progresi akor per mood. Deterministik untuk seed tertentu.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.services.audio.utils import SAMPLE_RATE, fade, normalize_peak

NOTE_INDEX = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


@dataclass(frozen=True)
class Mood:
    bpm: float
    chords: tuple[tuple[str, str], ...]  # (root, quality)
    pad: float
    arp: float
    bass: float
    kick: float
    hat: float
    arp_pattern: tuple[int, ...]
    octave: int = 3


MOODS: dict[str, Mood] = {
    "calm": Mood(70, (("C", "maj"), ("A", "min"), ("F", "maj"), ("G", "maj")), 0.9, 0.35, 0.35, 0.0, 0.0, (0, 2, 1, 2, 3, 2, 1, 2)),
    "happy": Mood(108, (("C", "maj"), ("G", "maj"), ("A", "min"), ("F", "maj")), 0.7, 0.6, 0.5, 0.5, 0.25, (0, 1, 2, 3, 2, 1, 2, 1)),
    "sad": Mood(62, (("A", "min"), ("F", "maj"), ("C", "maj"), ("G", "maj")), 0.9, 0.25, 0.3, 0.0, 0.0, (0, 2, 3, 2)),
    "tense": Mood(96, (("D", "min"), ("A#", "maj"), ("G", "min"), ("A", "maj")), 0.6, 0.3, 0.7, 0.55, 0.3, (0, 0, 2, 0, 1, 0, 2, 0)),
    "epic": Mood(100, (("D", "min"), ("A#", "maj"), ("C", "maj"), ("D", "min")), 0.9, 0.45, 0.8, 0.8, 0.3, (0, 2, 1, 3, 2, 1, 3, 2)),
    "mysterious": Mood(80, (("E", "min"), ("A", "min"), ("C", "maj"), ("B", "maj")), 0.8, 0.4, 0.4, 0.0, 0.12, (0, 3, 2, 1, 3, 2)),
    "neutral": Mood(90, (("C", "maj"), ("F", "maj"), ("A", "min"), ("G", "maj")), 0.75, 0.45, 0.45, 0.3, 0.15, (0, 1, 2, 3, 2, 1, 2, 3)),
}

ALIASES = {
    "tenang": "calm", "damai": "calm", "calm": "calm", "peaceful": "calm", "lembut": "calm", "soft": "calm",
    "senang": "happy", "gembira": "happy", "happy": "happy", "ceria": "happy", "bright": "happy", "fun": "happy",
    "sedih": "sad", "sad": "sad", "melankolis": "sad", "lonely": "sad", "duka": "sad",
    "tegang": "tense", "tense": "tense", "menegangkan": "tense", "suspense": "tense", "takut": "tense", "scary": "tense",
    "epik": "epic", "epic": "epic", "heroik": "epic", "heroic": "epic", "besar": "epic", "grand": "epic",
    "misterius": "mysterious", "mysterious": "mysterious", "aneh": "mysterious", "magis": "mysterious", "magic": "mysterious",
}


def resolve_mood(name: str) -> str:
    text = (name or "").strip().lower()
    if text in MOODS:
        return text
    for alias, mood in ALIASES.items():
        if alias in text:
            return mood
    return "neutral"


def _frequency(note: str, octave: int) -> float:
    semitone = NOTE_INDEX[note] + (octave + 1) * 12 - 69
    return 440.0 * 2 ** (semitone / 12.0)


def _chord_notes(root: str, quality: str) -> list[int]:
    base = NOTE_INDEX[root]
    third = 4 if quality == "maj" else 3
    return [base, (base + third) % 12, (base + 7) % 12, (base + 12) % 12]


def _pad_note(freq: float, length: int, rng: np.random.Generator) -> np.ndarray:
    t = np.arange(length) / SAMPLE_RATE
    out = np.zeros(length)
    for detune in (-0.004, 0.004):
        f = freq * (1 + detune)
        for harmonic in range(1, 7):
            out += np.sin(2 * np.pi * f * harmonic * t + rng.uniform(0, 2 * np.pi)) / (harmonic**1.6)
    attack = min(1.0, 1.0)
    envelope = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (length / SAMPLE_RATE - t) / 0.8).clip(0, 1)
    return (out * envelope * attack).astype(np.float32)


def _pluck(freq: float, length: int) -> np.ndarray:
    t = np.arange(length) / SAMPLE_RATE
    tone = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * t) + 0.12 * np.sin(2 * np.pi * 3 * freq * t)
    envelope = np.exp(-t / 0.28) * np.minimum(1.0, t / 0.004)
    return (tone * envelope).astype(np.float32)


def _bass_note(freq: float, length: int) -> np.ndarray:
    t = np.arange(length) / SAMPLE_RATE
    tone = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * 2 * freq * t)
    envelope = np.exp(-t / 0.6) * np.minimum(1.0, t / 0.01)
    return (tone * envelope).astype(np.float32)


def _kick() -> np.ndarray:
    length = int(0.28 * SAMPLE_RATE)
    t = np.arange(length) / SAMPLE_RATE
    freq = 45.0 + 85.0 * np.exp(-t / 0.03)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    return (np.sin(phase) * np.exp(-t / 0.09)).astype(np.float32)


def _hat(rng: np.random.Generator) -> np.ndarray:
    length = int(0.05 * SAMPLE_RATE)
    noise = rng.standard_normal(length)
    spectrum = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(length, 1.0 / SAMPLE_RATE)
    spectrum[freqs < 6000] = 0
    high = np.fft.irfft(spectrum, length)
    t = np.arange(length) / SAMPLE_RATE
    return (high * np.exp(-t / 0.012)).astype(np.float32)


def _reverb(samples: np.ndarray, rng: np.random.Generator, decay: float = 1.6, mix: float = 0.25) -> np.ndarray:
    length = int(decay * SAMPLE_RATE)
    t = np.arange(length) / SAMPLE_RATE
    impulse = rng.standard_normal(length) * np.exp(-t / (decay / 4.0))
    impulse[: int(0.012 * SAMPLE_RATE)] = 0
    size = len(samples) + length
    wet = np.fft.irfft(np.fft.rfft(samples, size) * np.fft.rfft(impulse, size), size)[: len(samples)]
    wet /= (np.max(np.abs(wet)) or 1.0)
    return (samples * (1 - mix) + wet * mix).astype(np.float32)


def generate_music(mood: str, duration: float, seed: int | None = None) -> tuple[np.ndarray, dict]:
    """Hasilkan musik latar. Mengembalikan (samples mono float32, meta)."""
    resolved = resolve_mood(mood)
    preset = MOODS[resolved]
    duration = float(max(1.0, min(duration, 600.0)))
    rng = np.random.default_rng(seed if seed is not None else abs(hash((resolved, round(duration, 1)))) % (2**32))
    n = int(duration * SAMPLE_RATE)
    beat = 60.0 / preset.bpm
    bar = beat * 4
    out = np.zeros(n + SAMPLE_RATE * 3, dtype=np.float32)

    def put(clip: np.ndarray, start: float, gain: float) -> None:
        index = int(start * SAMPLE_RATE)
        if index >= len(out) or index < 0:
            return
        end = min(len(out), index + len(clip))
        out[index:end] += clip[: end - index] * gain

    bars = int(np.ceil(duration / bar)) + 1
    for bar_index in range(bars):
        root, quality = preset.chords[bar_index % len(preset.chords)]
        notes = _chord_notes(root, quality)
        start = bar_index * bar
        # Pad: akor di oktaf 3–4
        pad_len = int((bar + 0.6) * SAMPLE_RATE)
        for note in notes[:3]:
            put(_pad_note(_frequency(_name(note), preset.octave), pad_len, rng), start, 0.16 * preset.pad)
        # Bass: nada dasar oktaf 2
        if preset.bass > 0:
            bass_len = int(beat * 2 * SAMPLE_RATE)
            for half in range(2):
                put(_bass_note(_frequency(root, 2), bass_len), start + half * beat * 2, 0.4 * preset.bass)
        # Arpeggio: nada akor oktaf 4–5
        if preset.arp > 0:
            steps = len(preset.arp_pattern)
            step_len = bar / steps
            for step, degree in enumerate(preset.arp_pattern):
                note = notes[degree % len(notes)]
                put(_pluck(_frequency(_name(note), preset.octave + 2), int(step_len * 1.6 * SAMPLE_RATE)),
                    start + step * step_len, 0.2 * preset.arp)
        # Drum
        if preset.kick > 0:
            for hit in range(4):
                put(_kick(), start + hit * beat, 0.55 * preset.kick)
        if preset.hat > 0:
            for hit in range(8):
                put(_hat(rng), start + hit * beat / 2, 0.12 * preset.hat)

    out = _reverb(out, rng)
    out = out[:n]
    out = normalize_peak(out, 0.7)
    out = fade(out, SAMPLE_RATE, min(1.5, duration * 0.2), min(2.0, duration * 0.3))
    return out.astype(np.float32), {"mood": mood, "resolved": resolved, "bpm": preset.bpm, "seed": seed, "ai": False}


def _name(semitone: int) -> str:
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return names[semitone % 12]
