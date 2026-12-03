"""Synth SFX prosedural (DSP) — bukan model AI.

Setiap cue dihasilkan dari noise berwarna, osilator, dan amplop sehingga
deterministik untuk seed tertentu. Semua keluaran mono float32 pada 44,1 kHz.
"""

from __future__ import annotations

import numpy as np

from app.services.audio.utils import SAMPLE_RATE, fade, loop_to_length, normalize_peak

CUES = [
    "rain", "wind", "thunder", "footsteps", "birds", "city", "waves", "fire",
    "heartbeat", "whoosh", "chime", "pop", "door", "night", "room",
]

# Sinonim (bahasa Indonesia & Inggris) untuk pemetaan cue dari naskah.
ALIASES = {
    "hujan": "rain", "gerimis": "rain", "rain": "rain", "storm": "rain", "drizzle": "rain",
    "angin": "wind", "wind": "wind", "breeze": "wind", "hembusan": "wind",
    "petir": "thunder", "thunder": "thunder", "geluduk": "thunder", "ledakan": "thunder", "explosion": "thunder",
    "langkah": "footsteps", "langkah kaki": "footsteps", "footsteps": "footsteps", "steps": "footsteps", "jalan kaki": "footsteps",
    "burung": "birds", "birds": "birds", "kicau": "birds", "bird": "birds",
    "kota": "city", "city": "city", "traffic": "city", "lalu lintas": "city", "keramaian": "city", "crowd": "city",
    "ombak": "waves", "waves": "waves", "sea": "waves", "laut": "waves", "pantai": "waves", "ocean": "waves",
    "api": "fire", "fire": "fire", "kebakaran": "fire", "campfire": "fire", "bara": "fire",
    "detak jantung": "heartbeat", "heartbeat": "heartbeat", "jantung": "heartbeat",
    "whoosh": "whoosh", "desir": "whoosh", "swish": "whoosh", "lewat": "whoosh",
    "lonceng": "chime", "chime": "chime", "bell": "chime", "denting": "chime",
    "pop": "pop", "klik": "pop", "click": "pop", "letupan": "pop",
    "pintu": "door", "door": "door", "pintu terbuka": "door", "pintu tertutup": "door",
    "malam": "night", "night": "night", "jangkrik": "night", "crickets": "night",
    "ruangan": "room", "room": "room", "interior": "room", "dalam ruangan": "room", "hening": "room",
}


def resolve_cue(name: str) -> str | None:
    text = (name or "").strip().lower()
    if not text:
        return None
    if text in CUES:
        return text
    for alias, cue in ALIASES.items():
        if alias in text:
            return cue
    return None


# ---------------------------------------------------------------------------
# Blok dasar
# ---------------------------------------------------------------------------


def _shaped_noise(n: int, rng: np.random.Generator, gain) -> np.ndarray:
    """Noise dengan respons magnitudo according to ``gain(freqs)`` (domain FFT)."""
    spectrum = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, 1.0 / SAMPLE_RATE)
    spectrum *= gain(freqs)
    out = np.fft.irfft(spectrum, n)
    peak = np.max(np.abs(out)) or 1.0
    return (out / peak).astype(np.float32)


def _band(freqs: np.ndarray, low: float, high: float, slope: float = 2.0) -> np.ndarray:
    response = np.ones_like(freqs)
    response *= 1.0 / (1.0 + (low / np.maximum(freqs, 1e-3)) ** (2 * slope))
    response *= 1.0 / (1.0 + (freqs / high) ** (2 * slope))
    return response


def _pink(freqs: np.ndarray) -> np.ndarray:
    return 1.0 / np.sqrt(np.maximum(freqs, 20.0))


def _brown(freqs: np.ndarray) -> np.ndarray:
    return 1.0 / np.maximum(freqs, 20.0)


def _brown_noise(n: int, rng: np.random.Generator, high: float = 4000.0) -> np.ndarray:
    return _shaped_noise(n, rng, lambda f: _brown(f) * _band(f, 20.0, high, 1.0))


def _lfo(n: int, rng: np.random.Generator, rates: tuple[float, ...] = (0.13, 0.31, 0.57)) -> np.ndarray:
    t = np.arange(n) / SAMPLE_RATE
    out = np.zeros(n)
    for rate in rates:
        phase = rng.uniform(0, 2 * np.pi)
        out += np.sin(2 * np.pi * rate * t + phase)
    out = (out / len(rates) + 1.0) / 2.0
    return out.astype(np.float32)


def _decay(n: int, tau: float) -> np.ndarray:
    t = np.arange(n) / SAMPLE_RATE
    return np.exp(-t / tau).astype(np.float32)


def _place(buffer: np.ndarray, clip: np.ndarray, start: int, gain: float = 1.0) -> None:
    if start >= len(buffer) or start < 0:
        return
    end = min(len(buffer), start + len(clip))
    buffer[start:end] += clip[: end - start] * gain


# ---------------------------------------------------------------------------
# Cue
# ---------------------------------------------------------------------------


def _rain(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    base = _shaped_noise(n, rng, lambda f: _pink(f) * _band(f, 500.0, 9000.0, 1.0)) * 0.55
    base *= 0.8 + 0.2 * _lfo(n, rng, (0.07, 0.19))
    drops = np.zeros(n, dtype=np.float32)
    count = int(duration * 22)
    for _ in range(count):
        length = int(rng.uniform(0.004, 0.018) * SAMPLE_RATE)
        t = np.arange(length) / SAMPLE_RATE
        freq = rng.uniform(1800, 6500)
        click = np.sin(2 * np.pi * freq * t) * np.exp(-t / rng.uniform(0.0015, 0.006))
        _place(drops, click.astype(np.float32), int(rng.uniform(0, max(1, n - length))), rng.uniform(0.05, 0.35))
    return base + drops


def _wind(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    low = _shaped_noise(n, rng, lambda f: _band(f, 120.0, 700.0, 1.5)) * (0.35 + 0.65 * _lfo(n, rng))
    whistle = _shaped_noise(n, rng, lambda f: _band(f, 600.0, 1300.0, 2.5)) * (0.1 + 0.5 * _lfo(n, rng, (0.21, 0.43)))
    return low * 0.8 + whistle * 0.35


def _thunder(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    rumble = _brown_noise(n, rng, 140.0)
    envelope = _decay(n, max(1.2, duration * 0.35))
    bumps = 0.6 + 0.4 * _lfo(n, rng, (1.7, 3.1, 5.3))
    crack_len = min(n, int(0.35 * SAMPLE_RATE))
    crack = _shaped_noise(crack_len, rng, lambda f: _band(f, 300.0, 6000.0, 1.0)) * _decay(crack_len, 0.07)
    out = rumble * envelope * bumps
    _place(out, crack.astype(np.float32), 0, 0.9)
    return out


def _footsteps(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    out = np.zeros(n, dtype=np.float32)
    interval = rng.uniform(0.48, 0.6)
    t = 0.15
    step = 0
    while t < duration - 0.2:
        length = int(0.16 * SAMPLE_RATE)
        tt = np.arange(length) / SAMPLE_RATE
        thud = np.sin(2 * np.pi * rng.uniform(70, 110) * tt) * np.exp(-tt / 0.035)
        scuff = _shaped_noise(length, rng, lambda f: _band(f, 900.0, 4500.0, 1.5)) * np.exp(-tt / 0.02)
        clip = (thud * 0.9 + scuff * 0.35).astype(np.float32)
        _place(out, clip, int(t * SAMPLE_RATE), 0.8 if step % 2 == 0 else 0.65)
        t += interval + rng.uniform(-0.04, 0.04)
        step += 1
    return out


def _birds(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    out = _shaped_noise(n, rng, lambda f: _band(f, 300.0, 2500.0, 1.0)) * 0.03
    t = rng.uniform(0.2, 0.8)
    while t < duration - 0.5:
        calls = int(rng.integers(1, 5))
        for index in range(calls):
            length = int(rng.uniform(0.05, 0.16) * SAMPLE_RATE)
            tt = np.arange(length) / SAMPLE_RATE
            f0 = rng.uniform(2400, 4800)
            f1 = f0 * rng.uniform(0.75, 1.35)
            freq = np.linspace(f0, f1, length)
            phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
            trill = 0.6 + 0.4 * np.sin(2 * np.pi * rng.uniform(18, 40) * tt)
            chirp = np.sin(phase) * trill * np.hanning(length)
            _place(out, chirp.astype(np.float32), int((t + index * rng.uniform(0.12, 0.22)) * SAMPLE_RATE), rng.uniform(0.2, 0.5))
        t += rng.uniform(0.9, 2.4)
    return out


def _city(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    hum = (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t) + 0.25 * np.sin(2 * np.pi * 180 * t)) * 0.05
    traffic = _brown_noise(n, rng, 900.0) * (0.35 + 0.4 * _lfo(n, rng, (0.05, 0.11, 0.23)))
    air = _shaped_noise(n, rng, lambda f: _band(f, 800.0, 5000.0, 1.0)) * 0.05
    out = (hum + traffic * 0.8 + air).astype(np.float32)
    horn_at = rng.uniform(1.5, max(2.0, duration - 1.0))
    length = int(0.35 * SAMPLE_RATE)
    tt = np.arange(length) / SAMPLE_RATE
    horn = (np.sin(2 * np.pi * 415 * tt) + np.sin(2 * np.pi * 520 * tt)) * np.hanning(length)
    _place(out, horn.astype(np.float32), int(horn_at * SAMPLE_RATE), 0.06)
    return out


def _waves(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    noise = _shaped_noise(n, rng, lambda f: _pink(f) * _band(f, 180.0, 4500.0, 1.0))
    t = np.arange(n) / SAMPLE_RATE
    period = rng.uniform(5.5, 7.5)
    phase = (t % period) / period
    swell = np.where(phase < 0.35, (phase / 0.35) ** 2, np.exp(-(phase - 0.35) * 3.2))
    hiss = _shaped_noise(n, rng, lambda f: _band(f, 2500.0, 9000.0, 1.5)) * swell**2 * 0.35
    return (noise * (0.25 + 0.75 * swell) + hiss).astype(np.float32)


def _fire(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    rumble = _brown_noise(n, rng, 500.0) * 0.35 * (0.7 + 0.3 * _lfo(n, rng, (0.3, 0.9)))
    crackle = np.zeros(n, dtype=np.float32)
    count = int(duration * 16)
    for _ in range(count):
        length = int(rng.uniform(0.002, 0.012) * SAMPLE_RATE)
        burst = rng.standard_normal(length).astype(np.float32) * _decay(length, rng.uniform(0.0008, 0.004))
        _place(crackle, burst, int(rng.uniform(0, max(1, n - length))), rng.uniform(0.1, 0.6))
    crackle = _shaped_noise(n, rng, lambda f: _band(f, 1500.0, 9000.0, 1.0)) * 0.0 + crackle
    return (rumble + crackle * 0.8).astype(np.float32)


def _heartbeat(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    out = np.zeros(n, dtype=np.float32)
    bpm = rng.uniform(62, 72)
    beat = 60.0 / bpm
    t = 0.1
    while t < duration - 0.5:
        for offset, gain in ((0.0, 1.0), (0.28, 0.7)):
            length = int(0.2 * SAMPLE_RATE)
            tt = np.arange(length) / SAMPLE_RATE
            thump = np.sin(2 * np.pi * 58 * tt) * np.exp(-tt / 0.045)
            _place(out, thump.astype(np.float32), int((t + offset) * SAMPLE_RATE), gain)
        t += beat
    return out


def _whoosh(duration: float, rng: np.random.Generator) -> np.ndarray:
    length = max(0.4, min(duration, 1.2))
    n = int(length * SAMPLE_RATE)
    noise = rng.standard_normal(n)
    spectrum = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SAMPLE_RATE)
    out = np.zeros(n, dtype=np.float32)
    # Sapuan pusat frekuensi: bagi menjadi beberapa pita dan amplop bergiliran.
    bands = 10
    for index in range(bands):
        centre = 300.0 * (2.0 ** (index * 0.55))
        weight = _band(freqs, centre * 0.75, centre * 1.35, 2.0)
        band = np.fft.irfft(spectrum * weight, n)
        position = (index + 0.5) / bands
        t = np.linspace(0, 1, n)
        envelope = np.exp(-((t - position) ** 2) / (2 * 0.09**2))
        out += (band * envelope).astype(np.float32)
    return out * np.hanning(n).astype(np.float32)


def _chime(duration: float, rng: np.random.Generator) -> np.ndarray:
    length = max(1.2, min(duration, 4.0))
    n = int(length * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    base = rng.choice([523.25, 659.25, 783.99, 880.0])
    partials = [(1.0, 1.0, 1.4), (2.76, 0.45, 0.9), (5.4, 0.25, 0.5), (8.93, 0.12, 0.3)]
    out = np.zeros(n)
    for ratio, amp, tau in partials:
        out += amp * np.sin(2 * np.pi * base * ratio * t) * np.exp(-t / tau)
    attack = np.minimum(1.0, t / 0.004)
    return (out * attack).astype(np.float32)


def _pop(duration: float, rng: np.random.Generator) -> np.ndarray:
    length = max(0.08, min(duration, 0.25))
    n = int(length * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    freq = np.linspace(520.0, 90.0, n)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    return (np.sin(phase) * np.exp(-t / 0.03)).astype(np.float32)


def _door(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    out = np.zeros(n, dtype=np.float32)
    creak_len = int(min(0.7, duration * 0.6) * SAMPLE_RATE)
    tt = np.arange(creak_len) / SAMPLE_RATE
    freq = 320 + 90 * np.sin(2 * np.pi * 2.3 * tt) + 60 * tt
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    creak = (np.sin(phase) + 0.5 * np.sin(2 * phase) + 0.25 * np.sin(3 * phase)) * np.hanning(creak_len)
    _place(out, creak.astype(np.float32), int(0.05 * SAMPLE_RATE), 0.25)
    thud_len = int(0.3 * SAMPLE_RATE)
    td = np.arange(thud_len) / SAMPLE_RATE
    thud = np.sin(2 * np.pi * 75 * td) * np.exp(-td / 0.06) + 0.3 * rng.standard_normal(thud_len) * np.exp(-td / 0.015)
    _place(out, thud.astype(np.float32), int(min(duration - 0.35, 0.75) * SAMPLE_RATE), 0.9)
    return out


def _night(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    cricket = np.sin(2 * np.pi * 4300 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 31 * t)))
    gate = (np.sin(2 * np.pi * 0.6 * t) > -0.2).astype(np.float32)
    gate = np.convolve(gate, np.ones(2000) / 2000, mode="same")
    air = _shaped_noise(n, rng, lambda f: _band(f, 200.0, 2500.0, 1.0)) * 0.04 * (0.5 + 0.5 * _lfo(n, rng))
    return (cricket * gate * 0.07 + air).astype(np.float32)


def _room(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(duration * SAMPLE_RATE)
    return _brown_noise(n, rng, 1200.0) * 0.12


_GENERATORS = {
    "rain": _rain, "wind": _wind, "thunder": _thunder, "footsteps": _footsteps, "birds": _birds,
    "city": _city, "waves": _waves, "fire": _fire, "heartbeat": _heartbeat, "whoosh": _whoosh,
    "chime": _chime, "pop": _pop, "door": _door, "night": _night, "room": _room,
}

# Cue yang sifatnya satu kejadian (tidak diulang-ulang).
_ONE_SHOT = {"thunder", "whoosh", "chime", "pop", "door"}

# Level relatif agar cue tidak terlalu timpang.
_GAIN = {
    "rain": 0.5, "wind": 0.45, "thunder": 0.9, "footsteps": 0.6, "birds": 0.45, "city": 0.45, "waves": 0.5,
    "fire": 0.5, "heartbeat": 0.7, "whoosh": 0.6, "chime": 0.5, "pop": 0.6, "door": 0.6, "night": 0.4, "room": 0.3,
}


def generate_sfx(cue: str, duration: float, seed: int | None = None) -> tuple[np.ndarray, dict]:
    """Hasilkan audio untuk sebuah cue. Mengembalikan (samples, meta)."""
    resolved = resolve_cue(cue)
    duration = float(max(0.3, min(duration, 120.0)))
    rng = np.random.default_rng(seed if seed is not None else abs(hash((cue, round(duration, 2)))) % (2**32))
    if resolved is None:
        samples = _room(duration, rng)
        return fade(normalize_peak(samples, 0.5), SAMPLE_RATE, 0.05, 0.05), {
            "cue": cue, "resolved": "room", "requested": cue, "note": "Cue tidak dikenal; memakai room tone.",
        }
    generator = _GENERATORS[resolved]
    if resolved in _ONE_SHOT:
        length = min(duration, {"thunder": 5.0, "whoosh": 1.2, "chime": 4.0, "pop": 0.25, "door": 1.2}[resolved])
        samples = generator(length, rng)
        if len(samples) < int(duration * SAMPLE_RATE):
            padded = np.zeros(int(duration * SAMPLE_RATE), dtype=np.float32)
            padded[: len(samples)] = samples
            samples = padded
    else:
        samples = generator(duration, rng)
    samples = normalize_peak(samples, 0.8) * _GAIN.get(resolved, 0.5)
    samples = fade(samples.astype(np.float32), SAMPLE_RATE, 0.03, 0.08)
    return samples.astype(np.float32), {"cue": cue, "resolved": resolved, "seed": seed, "ai": False}


def generate_bed(cues: list[str], duration: float, seed: int | None = None) -> tuple[np.ndarray, list[dict]]:
    """Gabungkan beberapa cue menjadi satu alas suara (ambience) untuk sebuah scene."""
    n = int(duration * SAMPLE_RATE)
    out = np.zeros(n, dtype=np.float32)
    metas: list[dict] = []
    for index, cue in enumerate(cues):
        samples, meta = generate_sfx(cue, duration, None if seed is None else seed + index)
        out += loop_to_length(samples, n) if len(samples) < n else samples[:n]
        metas.append(meta)
    if len(cues) > 1:
        out = out / max(1.0, len(cues) ** 0.5)
    return fade(out, SAMPLE_RATE, 0.25, 0.35), metas
