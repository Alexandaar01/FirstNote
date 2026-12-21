"""FirstNote's drum machine sounds: 16 pads, 5 kits, all made by maths (no recordings).

Each pad is a small recipe (a falling sine for a kick, noise for a hat, a few metal tones for a cowbell).
A kit is a set of multipliers that bends every recipe: lower and longer for the 808 kit, short and hard
for Punchy, crunchy for Lo-fi, sharp and bright for Electro.
"""

from functools import lru_cache

import numpy as np

SR = 22050

# pad id -> (name shown on screen, General MIDI drum note)
PADS = {
    "kick": ("Kick", 36), "kick2": ("Kick 2", 35), "snare": ("Snare", 38), "rim": ("Rim", 37),
    "clap": ("Clap", 39), "hat": ("Hat", 42), "openhat": ("Open hat", 46), "hat2": ("Pedal hat", 44),
    "tom_lo": ("Low tom", 41), "tom_mid": ("Mid tom", 47), "tom_hi": ("High tom", 50), "crash": ("Crash", 49),
    "ride": ("Ride", 51), "cowbell": ("Cowbell", 56), "shaker": ("Shaker", 70), "clave": ("Clave", 75),
}
DRUMS = tuple(PADS)
GM_DRUM = {k: v[1] for k, v in PADS.items()}

# pitch: tone frequency multiplier   decay: length multiplier   noise: noise level multiplier
# drive: soft clipping (0 = off)   crush: bits to keep (0 = off)   hold: sample-and-hold (1 = off)
KITS = {
    "Classic": dict(pitch=1.0, decay=1.0, noise=1.0, drive=0.0, crush=0, hold=1),
    "808": dict(pitch=0.85, decay=1.8, noise=0.8, drive=0.6, crush=0, hold=1),
    "Punchy": dict(pitch=1.05, decay=0.65, noise=1.0, drive=2.0, crush=0, hold=1),
    "Lo-fi": dict(pitch=0.9, decay=1.0, noise=1.2, drive=0.5, crush=7, hold=3),
    "Electro": dict(pitch=1.3, decay=0.75, noise=0.8, drive=1.0, crush=0, hold=1),
}
KIT_NAMES = tuple(KITS)


def _noise(n, seed):
    return np.random.RandomState(seed).uniform(-1, 1, n)


def _bright(x):
    """Keep the high part of noise (a cheap high-pass filter)."""
    return np.diff(x, prepend=0.0)


def _sweep(n, start, end, tau, sr):
    """A sine that falls from `start` Hz to `end` Hz: the heart of kicks and toms."""
    t = np.arange(n) / sr
    freq = end + (start - end) * np.exp(-t / tau)
    return np.sin(2 * np.pi * np.cumsum(freq) / sr)


def _recipe(name, k, sr):
    p, d, nz = k["pitch"], k["decay"], k["noise"]

    def n_of(sec):
        return max(8, int(sec * d * sr))

    def env(n, tau):
        return np.exp(-np.arange(n) / (tau * d * sr))
    if name == "kick":
        n = n_of(0.32)
        y = _sweep(n, 160 * p, 48 * p, 0.045, sr) * env(n, 0.11)
        y[:int(0.004 * sr)] += 0.4 * _noise(int(0.004 * sr), 1)
    elif name == "kick2":
        n = n_of(0.45)
        y = _sweep(n, 110 * p, 38 * p, 0.07, sr) * env(n, 0.2)
    elif name == "snare":
        n = n_of(0.22)
        t = np.arange(n) / sr
        y = 0.55 * nz * _noise(n, 2) * env(n, 0.07) + 0.45 * np.sin(2 * np.pi * 185 * p * t) * env(n, 0.05)
    elif name == "rim":
        n = max(8, int(0.05 * sr))
        t = np.arange(n) / sr
        y = (0.7 * np.sin(2 * np.pi * 1750 * p * t) + 0.5 * nz * _noise(n, 3)) * np.exp(-t / (0.008 * d))
    elif name == "clap":
        n = n_of(0.2)
        y = nz * _noise(n, 4) * env(n, 0.06)
        for off in (0, 0.011, 0.022):
            a = int(off * sr)
            y[a:a + int(0.006 * sr)] *= 2.2
        y *= 0.5
    elif name in ("hat", "openhat", "hat2"):
        sec, tau = {"hat": (0.07, 0.018), "openhat": (0.4, 0.12), "hat2": (0.05, 0.012)}[name]
        n = n_of(sec)
        y = 0.55 * nz * _bright(_noise(n, 5 if name != "hat2" else 6)) * env(n, tau)
    elif name in ("tom_lo", "tom_mid", "tom_hi"):
        base = {"tom_lo": 100, "tom_mid": 145, "tom_hi": 205}[name] * p
        n = n_of(0.35)
        y = _sweep(n, base * 1.6, base, 0.05, sr) * env(n, 0.12)
    elif name == "crash":
        n = n_of(1.1)
        y = 0.4 * nz * _bright(_noise(n, 7)) * env(n, 0.35)
    elif name == "ride":
        n = n_of(0.8)
        t = np.arange(n) / sr
        metal = sum(np.sin(2 * np.pi * f * p * t) for f in (2650, 3480, 4500, 5900)) / 4
        y = (0.5 * metal + 0.2 * nz * _bright(_noise(n, 8))) * env(n, 0.22)
    elif name == "cowbell":
        n = n_of(0.3)
        t = np.arange(n) / sr
        y = 0.5 * (np.sign(np.sin(2 * np.pi * 540 * p * t)) + np.sign(np.sin(2 * np.pi * 810 * p * t))) * env(n, 0.07)
        y *= 0.5
    elif name == "shaker":
        n = n_of(0.09)
        t = np.arange(n) / sr
        y = 0.7 * nz * _bright(_noise(n, 9)) * np.minimum(1, t / 0.012) * env(n, 0.03)
    else:  # clave
        n = max(8, int(0.09 * sr * d))
        t = np.arange(n) / sr
        y = np.sin(2 * np.pi * 2450 * p * t) * np.exp(-t / (0.02 * d))
    return y


@lru_cache(maxsize=256)
def synth(name, kit="Classic", sr=SR):
    """One drum hit as float32 samples, scaled to a comfortable, even loudness."""
    k = KITS.get(kit, KITS["Classic"])
    y = _recipe(name if name in PADS else "kick", k, sr)
    if k["hold"] > 1:
        y = np.repeat(y[::k["hold"]], k["hold"])[:len(y)]
    if k["crush"]:
        steps = 2 ** (k["crush"] - 1)
        y = np.round(y * steps / max(np.abs(y).max(), 1e-9)) / steps * np.abs(y).max()
    if k["drive"]:
        y = np.tanh(y * (1 + k["drive"])) / np.tanh(1 + k["drive"])
    peak = float(np.abs(y).max())
    return (y / peak * 0.85 if peak > 0 else y).astype(np.float32)


@lru_cache(maxsize=256)
def pitched(name, kit, semitones, sr=SR):
    """The same hit played higher or lower (by stretching it, like a sampler does)."""
    y = synth(name, kit, sr)
    if not semitones:
        return y
    ratio = 2 ** (semitones / 12.0)
    n = max(8, int(len(y) / ratio))
    return np.interp(np.arange(n) * ratio, np.arange(len(y)), y).astype(np.float32)
