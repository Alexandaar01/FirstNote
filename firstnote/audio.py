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
# Covers what BandLab, GarageBand, FL Studio, Logic Pro, Ableton and others export.
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".aif", ".aiff", ".aifc", ".caf", ".wma", ".opus", ".webm"}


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
    if ext in (".aif", ".aiff", ".aifc"):
        try:
            return _resample(*_load_aiff(path), sr), sr
        except ValueError:
            pass  # compressed AIFF-C, let ffmpeg try
    return _load_ffmpeg(path, sr), sr


def _load_aiff(path):
    """Read uncompressed AIFF/AIFF-C (what GarageBand and Logic export) without ffmpeg."""
    import struct
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"FORM" or data[8:12] not in (b"AIFF", b"AIFC"):
        raise ValueError("not an AIFF file")
    pos, comm, ssnd = 12, None, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack(">I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]
        if cid == b"COMM":
            comm = body
        elif cid == b"SSND":
            offset = struct.unpack(">I", body[:4])[0]
            ssnd = body[8 + offset:]
        pos += 8 + size + (size & 1)
    if comm is None or ssnd is None:
        raise ValueError("AIFF file is missing audio")
    channels, _, bits = struct.unpack(">hIh", comm[:8])
    exp, mant = struct.unpack(">HQ", comm[8:18])  # 80-bit float sample rate
    rate = mant * 2.0 ** ((exp & 0x7FFF) - 16383 - 63)
    little = data[8:12] == b"AIFC" and comm[18:22] == b"sowt"
    if data[8:12] == b"AIFC" and comm[18:22] not in (b"NONE", b"sowt"):
        raise ValueError("compressed AIFF-C")
    width = (bits + 7) // 8
    if width == 1:
        x = np.frombuffer(ssnd, np.int8).astype(np.float32) / 128
    elif width == 2:
        x = np.frombuffer(ssnd[:len(ssnd) // 2 * 2], "<i2" if little else ">i2").astype(np.float32) / 32768
    elif width == 3:
        b = np.frombuffer(ssnd[:len(ssnd) // 3 * 3], np.uint8).reshape(-1, 3).astype(np.int32)
        if little:
            b = b[:, ::-1]
        ints = (b[:, 0] << 16) | (b[:, 1] << 8) | b[:, 2]
        x = np.where(ints >= 1 << 23, ints - (1 << 24), ints).astype(np.float32) / (1 << 23)
    elif width == 4:
        x = np.frombuffer(ssnd[:len(ssnd) // 4 * 4], "<i4" if little else ">i4").astype(np.float32) / (1 << 31)
    else:
        raise ValueError("unsupported AIFF sample size")
    x = x[: len(x) // channels * channels].reshape(-1, channels).mean(axis=1)
    return x, int(round(rate))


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
        lines = proc.stderr.decode(errors="ignore").strip().splitlines()
        detail = lines[-1] if lines else "unknown problem"
        raise AudioError(f"FirstNote couldn't read '{os.path.basename(path)}'. The file may be damaged or not "
                         f"really audio. ({detail})")
    return np.frombuffer(proc.stdout, np.float32).copy()


def save_wav(path, samples, sr=SAMPLE_RATE):
    """Write float samples to a 16-bit WAV: mono (a flat array) or stereo (an array of shape (n, 2))."""
    samples = np.asarray(samples)
    channels = samples.shape[1] if samples.ndim == 2 else 1
    data = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())
