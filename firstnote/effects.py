"""Simple, original sound effects for a track: drive, chorus, delay and reverb (plain maths on the samples).

Each effect takes float samples and returns float samples of the same length. More studio-style effects (EQ, compressor,
limiter and so on) come in the mixer version (see ROADMAP.md).
"""

from functools import lru_cache

import numpy as np

SR = 22050

# The settings of a track's effects, with their safe ranges. Everything is 0 (off) by default.
FX_DEFAULTS = dict(drive=0.0, chorus=0.0, delay=0.0, delay_steps=4, feedback=0.35, reverb=0.0, room=0.5)
FX_RANGES = dict(drive=(0.0, 1.0), chorus=(0.0, 1.0), delay=(0.0, 1.0), delay_steps=(1, 16), feedback=(0.0, 0.85),
                 reverb=(0.0, 1.0), room=(0.0, 1.0))
TUNE_DEFAULTS = dict(octave=0, semitones=0, cents=0, attack=1.0, release=1.0, tone=0.0)
TUNE_RANGES = dict(octave=(-3, 3), semitones=(-12, 12), cents=(-100, 100), attack=(0.2, 5.0), release=(0.2, 5.0), tone=(-1.0, 1.0))


def clean(values, defaults, ranges):
    """A complete, safe settings dict: unknown keys dropped, missing ones defaulted, numbers clamped."""
    out = dict(defaults)
    if isinstance(values, dict):
        for k, (lo, hi) in ranges.items():
            try:
                out[k] = min(hi, max(lo, float(values.get(k, out[k]))))
            except (TypeError, ValueError):
                pass
    for k in ("octave", "semitones", "delay_steps"):
        if k in out:
            out[k] = int(round(out[k]))
    return out


def clean_fx(values):
    return clean(values, FX_DEFAULTS, FX_RANGES)


def clean_tune(values):
    return clean(values, TUNE_DEFAULTS, TUNE_RANGES)


def has_fx(fx):
    fx = clean_fx(fx)
    return fx["drive"] > 0 or fx["chorus"] > 0 or fx["delay"] > 0 or fx["reverb"] > 0


def pitch_offset(tune):
    """How many semitones (with decimals) a track's tuning moves every note."""
    t = clean_tune(tune)
    return t["octave"] * 12 + t["semitones"] + t["cents"] / 100.0


def tune_key(tune):
    """The (attack x, release x, tone) part of the tuning, as a tuple the note cache can use."""
    t = clean_tune(tune)
    if t["attack"] == 1.0 and t["release"] == 1.0 and t["tone"] == 0.0:
        return ()
    return (round(t["attack"], 3), round(t["release"], 3), round(t["tone"], 3))


def drive(y, amount):
    """Soft clipping: warm at low settings, crunchy at high ones. The loudness stays about the same."""
    if amount <= 0:
        return y
    peak = float(np.abs(y).max())
    if peak < 1e-9:
        return y
    k = 1 + 9 * amount
    return np.tanh(k * y / peak) / np.tanh(k) * peak


def chorus(y, amount, sr=SR):
    """Thickens the sound by mixing in copies that are slightly late by a wobbling amount."""
    if amount <= 0:
        return y
    n = len(y)
    t = np.arange(n) / sr
    out = y.astype(np.float64).copy()
    for rate, phase, base in ((0.7, 0.0, 0.017), (1.1, 2.1, 0.023)):
        delay = (base + 0.0045 * amount * np.sin(2 * np.pi * rate * t + phase)) * sr
        out += np.interp(np.arange(n) - delay, np.arange(n), y, left=0.0) * (0.55 * amount)
    return (out / (1 + 1.1 * amount)).astype(np.float32)


def delay(y, mix, seconds, feedback, sr=SR):
    """Echoes: copies that come back every `seconds`, each quieter by `feedback`."""
    if mix <= 0 or seconds <= 0:
        return y
    shift = max(1, int(seconds * sr))
    out = y.astype(np.float64).copy()
    gain, echo = 1.0, y.astype(np.float64)
    for k in range(1, 13):
        gain *= feedback
        if gain < 0.02 or shift * k >= len(y):
            break
        echo = np.concatenate([np.zeros(shift), echo[:-shift]])
        out += mix * gain * echo
    return out.astype(np.float32)


@lru_cache(maxsize=16)
def _room(size, sr):
    """A made-up room: noise that fades away, darker as it fades (like real rooms). `size` 0..1 is small to cathedral."""
    seconds = 0.25 + 2.6 * size
    n = int(seconds * sr)
    rng = np.random.RandomState(1234)
    t = np.arange(n) / sr
    noise = rng.randn(n)
    dark = np.exp(-t * (1.0 / max(seconds * 0.35, 0.05)))             # high frequencies leave first
    smooth = np.convolve(noise, np.ones(6) / 6, "same")
    ir = (dark * noise * 0.4 + (1 - dark) * smooth * 0.9) * np.exp(-6.9 * t / seconds)
    ir[0] = 0.0
    return ir / np.sqrt(np.sum(ir ** 2))


def reverb(y, mix, size=0.5, sr=SR):
    """Puts the sound in a room. The sound's tail rings on for a while, so the result is a bit longer than the input."""
    if mix <= 0:
        return y
    ir = _room(round(float(size), 2), sr)
    n = len(y) + len(ir)
    fft_size = 1 << int(np.ceil(np.log2(n)))
    wet = np.fft.irfft(np.fft.rfft(y, fft_size) * np.fft.rfft(ir, fft_size), fft_size)[:n]
    out = np.zeros(n)
    out[:len(y)] += (1 - 0.5 * mix) * y
    out += wet * (0.9 * mix)
    return out.astype(np.float32)


def apply(y, fx, step_seconds, sr=SR):
    """Run a track through its effects: drive, chorus, delay, then reverb. The result can be longer (echoes and reverb ring on)."""
    fx = clean_fx(fx)
    if not has_fx(fx):
        return y
    y = drive(y, fx["drive"])
    y = chorus(y, fx["chorus"], sr)
    if fx["delay"] > 0:
        extra = int(min(3.0, step_seconds * fx["delay_steps"] * 6) * sr)
        y = delay(np.concatenate([y, np.zeros(extra, np.float32)]), fx["delay"], step_seconds * fx["delay_steps"], fx["feedback"], sr)
    return reverb(y, fx["reverb"], fx["room"], sr)


# Starting points for the effects (every one is a plain set of the knob values above).
FX_PRESETS = {
    "Clean": {},
    "Warm room": dict(reverb=0.28, room=0.3),
    "Big hall": dict(reverb=0.55, room=0.9),
    "Slap echo": dict(delay=0.35, delay_steps=3, feedback=0.2),
    "Dreamy": dict(chorus=0.5, reverb=0.45, room=0.7, delay=0.3, delay_steps=6, feedback=0.5),
    "Crunch": dict(drive=0.5),
    "Lo-fi": dict(drive=0.25, chorus=0.3, reverb=0.1, room=0.2),
    "Wide": dict(chorus=0.7, reverb=0.2, room=0.4),
}
