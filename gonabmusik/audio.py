"""Load an audio file as mono samples.

WAV files load with Python's built-in tools. Other formats (MP3, M4A, FLAC,
OGG, AIFF) are decoded with ffmpeg if it is installed.
"""

import os
import shutil
import subprocess
import wave

import numpy as np

SAMPLE_RATE = 22050
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".aif", ".aiff", ".wma", ".opus"}


class AudioError(Exception):
    pass


def ffmpeg_path():
    return shutil.which("ffmpeg")


def load(path, sr=SAMPLE_RATE):
    """Return (samples, sample_rate) as mono float32 in the range -1..1."""
    if not os.path.isfile(path):
        raise AudioError(f"File not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".wav":
        try:
            return _resample(*_load_wav(path), sr), sr
        except (wave.Error, EOFError):
            pass  # unusual WAV encoding, let ffmpeg try
    return _load_ffmpeg(path, sr), sr


def _load_wav(path):
    with wave.open(path, "rb") as w:
        channels, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(w.getnframes())
    if width == 1:
        data = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128) / 128
    elif width == 2:
        data = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
    elif width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        ints = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        ints = np.where(ints >= 1 << 23, ints - (1 << 24), ints)
        data = ints.astype(np.float32) / (1 << 23)
    elif width == 4:
        data = np.frombuffer(raw, "<i4").astype(np.float32) / (1 << 31)
    else:
        raise wave.Error("unsupported sample width")
    data = data.reshape(-1, channels).mean(axis=1)
    return data, rate


def _resample(data, rate, sr):
    if rate == sr or len(data) == 0:
        return data.astype(np.float32)
    n = int(round(len(data) * sr / rate))
    x_old = np.linspace(0, 1, len(data), endpoint=False)
    x_new = np.linspace(0, 1, n, endpoint=False)
    return np.interp(x_new, x_old, data).astype(np.float32)


def _load_ffmpeg(path, sr):
    exe = ffmpeg_path()
    if not exe:
        raise AudioError(
            "This file type needs ffmpeg. Install it (Mac: 'brew install ffmpeg', "
            "Windows: 'winget install ffmpeg', Linux: 'sudo apt install ffmpeg') "
            "or convert the file to WAV."
        )
    cmd = [exe, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        raise AudioError(f"ffmpeg could not read {path}: {proc.stderr.decode(errors='ignore').strip()}")
    return np.frombuffer(proc.stdout, np.float32).copy()


def save_wav(path, samples, sr=SAMPLE_RATE):
    """Write mono float samples to a 16-bit WAV (used by tests and demos)."""
    data = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())
