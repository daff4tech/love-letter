"""Utilitas audio (NumPy + soundfile + FFmpeg)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from app.core.ffmpeg import get_ffmpeg

SAMPLE_RATE = 44100


def to_mono(samples: np.ndarray) -> np.ndarray:
    array = np.asarray(samples, dtype=np.float32)
    if array.ndim == 2:
        array = array.mean(axis=1)
    return array


def read_audio(path: Path | str) -> tuple[np.ndarray, int]:
    data, sample_rate = sf.read(str(path), dtype="float32", always_2d=True)
    return to_mono(data), int(sample_rate)


def write_audio(path: Path | str, samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.asarray(samples, dtype=np.float32), sample_rate, subtype="PCM_16")
    return path


def decode_with_ffmpeg(path: Path | str, sample_rate: int = 16000, channels: int = 1) -> np.ndarray:
    """Decode berkas audio/video apa pun menjadi float32 lewat FFmpeg."""
    command = [
        get_ffmpeg(), "-v", "error", "-nostdin", "-i", str(path),
        "-vn", "-f", "f32le", "-ac", str(channels), "-ar", str(sample_rate), "-",
    ]
    result = subprocess.run(command, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg gagal mendekode {path}: {result.stderr.decode(errors='replace')[:300]}")
    return np.frombuffer(result.stdout, dtype=np.float32).copy()


def resample(samples: np.ndarray, sr_from: int, sr_to: int) -> np.ndarray:
    if sr_from == sr_to or len(samples) == 0:
        return np.asarray(samples, dtype=np.float32)
    command = [
        get_ffmpeg(), "-v", "error", "-nostdin",
        "-f", "f32le", "-ac", "1", "-ar", str(sr_from), "-i", "-",
        "-f", "f32le", "-ac", "1", "-ar", str(sr_to), "-",
    ]
    result = subprocess.run(command, input=np.asarray(samples, dtype=np.float32).tobytes(), capture_output=True)
    if result.returncode != 0:  # pragma: no cover
        raise RuntimeError(f"FFmpeg gagal resample: {result.stderr.decode(errors='replace')[:300]}")
    return np.frombuffer(result.stdout, dtype=np.float32).copy()


def duration(samples: np.ndarray, sample_rate: int) -> float:
    return float(len(samples)) / float(sample_rate or 1)


def peak(samples: np.ndarray) -> float:
    return float(np.max(np.abs(samples))) if len(samples) else 0.0


def rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64)))) if len(samples) else 0.0


def rms_db(samples: np.ndarray) -> float:
    value = rms(samples)
    return float(20 * np.log10(value)) if value > 1e-9 else -120.0


def normalize_peak(samples: np.ndarray, target: float = 0.89) -> np.ndarray:
    current = peak(samples)
    if current <= 1e-6:
        return samples
    return (samples * (target / current)).astype(np.float32)


def fade(samples: np.ndarray, sample_rate: int, fade_in: float = 0.0, fade_out: float = 0.0) -> np.ndarray:
    out = np.array(samples, dtype=np.float32, copy=True)
    n_in = min(len(out), int(fade_in * sample_rate))
    n_out = min(len(out), int(fade_out * sample_rate))
    if n_in > 0:
        out[:n_in] *= np.linspace(0.0, 1.0, n_in, dtype=np.float32)
    if n_out > 0:
        out[-n_out:] *= np.linspace(1.0, 0.0, n_out, dtype=np.float32)
    return out


def trim_silence(samples: np.ndarray, sample_rate: int, threshold_db: float = -45.0, pad: float = 0.04) -> np.ndarray:
    if len(samples) == 0:
        return samples
    threshold = 10 ** (threshold_db / 20.0)
    mask = np.abs(samples) > threshold
    if not mask.any():
        return samples
    indices = np.flatnonzero(mask)
    start = max(0, int(indices[0] - pad * sample_rate))
    end = min(len(samples), int(indices[-1] + pad * sample_rate))
    return samples[start:end]


def place(mix: np.ndarray, clip: np.ndarray, start_sec: float, sample_rate: int, gain: float = 1.0) -> None:
    """Tambahkan ``clip`` ke ``mix`` mulai pada detik ``start_sec`` (in-place)."""
    start = int(round(start_sec * sample_rate))
    if start < 0:
        clip = clip[-start:]
        start = 0
    end = min(len(mix), start + len(clip))
    if end <= start:
        return
    mix[start:end] += clip[: end - start] * gain


def soft_limit(samples: np.ndarray, ceiling: float = 0.95) -> np.ndarray:
    """Pembatas lunak (tanh) agar puncak tidak melewati ``ceiling``."""
    array = np.asarray(samples, dtype=np.float32)
    return (np.tanh(array / ceiling) * ceiling).astype(np.float32)


def envelope(samples: np.ndarray, sample_rate: int, window: float = 0.05) -> np.ndarray:
    """Amplop RMS bergulir (untuk ducking)."""
    if len(samples) == 0:
        return np.zeros(0, dtype=np.float32)
    size = max(1, int(window * sample_rate))
    squared = np.square(samples, dtype=np.float64)
    kernel = np.ones(size, dtype=np.float64) / size
    return np.sqrt(np.convolve(squared, kernel, mode="same")).astype(np.float32)


def loop_to_length(samples: np.ndarray, length: int, crossfade: int = 2048) -> np.ndarray:
    """Ulangi klip hingga panjang ``length`` dengan sambungan silang halus."""
    if len(samples) == 0:
        return np.zeros(length, dtype=np.float32)
    if len(samples) >= length:
        return np.asarray(samples[:length], dtype=np.float32)
    out = np.zeros(length, dtype=np.float32)
    position = 0
    first = True
    while position < length:
        chunk = np.asarray(samples, dtype=np.float32)
        if not first and crossfade > 0 and len(chunk) > crossfade:
            ramp = np.linspace(0.0, 1.0, crossfade, dtype=np.float32)
            out[position : position + crossfade] *= 1.0 - ramp
            chunk = chunk.copy()
            chunk[:crossfade] *= ramp
        end = min(length, position + len(chunk))
        out[position:end] += chunk[: end - position]
        position = end
        first = False
    return out
